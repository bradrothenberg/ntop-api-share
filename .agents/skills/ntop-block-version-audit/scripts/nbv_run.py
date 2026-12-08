# Entry point for ntop-block-version-audit. Runs INSIDE nTop's Python Console.
# The host sets NBV_CFG (path to a job JSON) first, then sends this file:
#   ntc.ps1 -Lines "NBV_CFG=r'C:/abs/job.json'" -File nbv_run.py
# run_batch.ps1 does this for you. Job JSON keys:
#   mode          'registry' | 'audit' | 'update'
#   skill_dir     absolute path of this skill (to load nbv_lib.py)
#   result_path   where to write the result JSON
#   log_path      progress log (one line per stage; watch it with watch_ntop.ps1)
#   work_path     the COPY of the notebook to open (audit/update). Never the original.
#   source_path   the original file, recorded in the result only
#   release_path  optional release table JSON
#   select        'registry' | 'release' | 'both'  (which updates to act on; default 'both')
#   include_custom_blocks  bool, walk custom-block internals in audit (default true)
import json as _json
import os as _os
import time as _time
import traceback as _tb

_cfg = _json.load(open(NBV_CFG, encoding='utf-8'))
exec(compile(open(_os.path.join(_cfg['skill_dir'], 'scripts', 'nbv_lib.py'), encoding='utf-8').read(),
             'nbv_lib.py', 'exec'))


def _log(stage, event, **kv):
    line = ' | '.join([_time.strftime('%Y-%m-%d %H:%M:%S'), stage, event] + ['%s=%s' % kv_ for kv_ in kv.items()])
    with open(_cfg['log_path'], 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def _save(res):
    tmp = _cfg['result_path'] + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        _json.dump(res, f, indent=1, default=str)
    _os.replace(tmp, _cfg['result_path'])


def _version():
    try:
        import nTopExtension as _e
        return str(_e.ntop_version).split()[0]
    except Exception:
        return 'unknown'


def _rows_for(G, reg, release, select, scope):
    rows = []
    for bid, n in G['nodes'].items():
        fid = n.get('funcId')
        if not fid or is_skipped(fid) or n['kind'] == 'var':
            continue
        base, ver = parse_id(fid)
        p = plan_target(fid, reg, release, select)
        row = dict(scope=scope, block=bid, kind=n['kind'], funcId=fid, version=ver_str(ver),
                   status='current', target='', reason='')
        if p:
            tgt, ch, why = p
            row.update(target=tgt or '', reason=why,
                       status='update_available' if tgt else ('no_successor' if why != 'not_in_registry' else 'not_in_registry'))
            if ch and ch.get('notes'):
                row['release_note'] = ch['notes']
        rows.append(row)
    return rows


def _main():
    mode = _cfg['mode']
    select = _cfg.get('select', 'both')
    open(_cfg['log_path'], 'w').close()
    res = {'mode': mode, 'ntop_version': _version(), 'source': _cfg.get('source_path'),
           'work': _cfg.get('work_path'), 'started': _time.strftime('%Y-%m-%d %H:%M:%S')}
    _log('job', 'start', mode=mode)

    if mode == 'registry':
        ids = notebook.list_available_blocks('')
        res['identifiers'] = sorted(ids)
        res['count'] = len(ids)
        _save(res)
        _log('job', 'done', count=len(ids))
        return

    # identifiers as stored on disk, before nTop migrates anything on load
    import re as _re
    with open(_cfg['work_path'], 'rb') as f:
        _txt = f.read().decode('latin-1')
    disk_ids = set(m.group(0) for m in _re.finditer(
        r'(?<![A-Za-z0-9_.])[a-z][a-z0-9_.]{2,}<[a-z][a-z0-9_,<>.]*>(?:\[[0-9]+(?:\.[0-9]+)*\])?', _txt))
    del _txt

    t = _time.perf_counter()
    notebook.open_notebook(_cfg['work_path'])
    _log('open', 'done', s=round(_time.perf_counter() - t, 1))
    reg = build_registry(notebook.list_available_blocks(''))
    release = ReleaseTable(_cfg.get('release_path'))

    rx_path = _cfg['result_path'] + '.recipe.json'

    def _rx():
        try:
            return recipe_index(rx_path)
        except Exception as e:
            _log('recipe', 'FAILED', error=repr(e)[:150])
            return None
    rx = _rx()
    G = walk_graph(rx)
    rows = _rows_for(G, reg, release, select, 'notebook')
    if _cfg.get('include_custom_blocks', True):
        for cb in notebook.list_custom_blocks():
            try:
                notebook.open_custom_block(cb['name'])
                rows += _rows_for(walk_graph(), reg, release, select, 'custom_block:' + cb['name'])
            except Exception as e:
                res.setdefault('errors', []).append('custom block %s: %s' % (cb['name'], e))
            finally:
                if notebook.current_open_custom_block().get('name'):
                    notebook.close_current_open_custom_block()
    # nTop upgrades some blocks by itself when it loads a file; the file keeps the old
    # version until it's saved. Old on disk + newer of the same overload live = auto-upgraded.
    live = {}
    for r in rows:
        b, v = parse_id(r['funcId'])
        live[b] = max(live.get(b, (0,)), v)
    for fid in sorted(disk_ids):
        if is_skipped(fid):
            continue
        b, v = parse_id(fid)
        if b in live and live[b] > v and not any(r['funcId'] == fid for r in rows):
            rows.append(dict(scope='notebook', block='(on load)', kind='auto', funcId=fid, version=ver_str(v),
                             target=next(r['funcId'] for r in rows if parse_id(r['funcId']) == (b, live[b])),
                             status='auto_updated_on_open', reason='nTop migrated it when the file was opened'))
    auto = [r for r in rows if r['status'] == 'auto_updated_on_open']
    res['blocks'] = rows
    _log('audit', 'done', blocks=len(rows), updates=sum(r['status'] == 'update_available' for r in rows),
         auto=len(auto))

    if mode == 'audit':
        res['file_status'] = 'NEEDS_UPDATE' if any(r['status'] in ('update_available', 'auto_updated_on_open')
                                                   for r in rows) else 'CURRENT'
        _save(res)
        _log('job', 'done')
        return

    # save_notebook() raises a GUI modal ("Save With Failing Function") and blocks the console
    # when the notebook holds a block whose function this build doesn't have (missing toolkit,
    # removed or pre-release version). Signal: block_state error "Unknown block. The block is
    # from a Toolkit or Connector that is not installed..." (6.4.3). Such a block whose
    # replacement we know is swapped FIRST, and nothing is saved until none are left; any other
    # one means the file can't be saved by a script at all.
    def _failing(g):
        out = {}
        for n in g['nodes'].values():
            if n['kind'] == 'var':
                continue
            s = state(n['id'])
            if s['buildState'] == 'e_FAILED' and str(s.get('error', '')).startswith('Unknown block'):
                out[n['id']] = n.get('funcId') or 'no function'
        return out

    def _abort(code, detail):
        for r in rows:
            if r['status'] in ('update_available', 'auto_updated_on_open', 'AUTO_UPDATED') \
                    or r.get('unsaved'):
                r.update(status='NOT_UPDATABLE', code=code, detail=detail[:400])
            r.pop('unsaved', None)

    fail = _failing(G)
    fixable = {b for b, f in fail.items() if (plan_target(f, reg, release, select) or (None,))[0]}
    blocking = {b: f for b, f in fail.items() if b not in fixable}
    if blocking:
        lst = ', '.join('"%s" (%s)' % kv for kv in sorted(blocking.items()))
        _abort('notebook_has_failing_function',
               'not saved: nTop would ask "Save With Failing Function". No known replacement for: ' + lst)
        res.update(blocks=rows, file_status='NOT_UPDATABLE', failing_functions=sorted(blocking),
                   finished=_time.strftime('%Y-%m-%d %H:%M:%S'))
        _save(res)
        _log('job', 'done', status='NOT_UPDATABLE', reason='failing_function')
        return
    deferred = bool(fail)   # True while replaceable failing blocks remain: no saving yet
    if fail:
        _log('failing', 'replace first', blocks=len(fail))

    if auto:
        if not deferred:
            notebook.save_notebook()   # persist what nTop migrated on load
        for r in auto:
            r['status'] = 'AUTO_UPDATED'
            if deferred:
                r['unsaved'] = True

    # ---- update: one block at a time, checkpoint after each success, roll back on failure
    for r in rows:
        if r['status'] == 'update_available' and r['scope'] != 'notebook':
            r['status'] = 'NOT_UPDATABLE'
            r['code'] = 'custom_block_internal'
    attempted = set()
    aborted = False
    for _ in range(500):
        G = walk_graph(rx)
        todo = None
        cands = sorted(G['nodes'].items(), key=lambda kv: kv[0] not in fail)   # failing blocks first
        for bid, n in cands:
            fid = n.get('funcId')
            if n['kind'] == 'var' or (bid, fid) in attempted:
                continue
            p = plan_target(fid, reg, release, select)
            if p and p[0]:
                todo = (bid, fid, p)
                break
        if not todo:
            break
        bid, fid, (tgt, ch, why) = todo
        attempted.add((bid, fid))
        row = next((x for x in rows if x['block'] == bid and x['funcId'] == fid and x['scope'] == 'notebook'), None)
        if row is None:
            row = dict(scope='notebook', block=bid, kind=G['nodes'][bid]['kind'], funcId=fid,
                       version=ver_str(parse_id(fid)[1]), target=tgt, reason=why)
            rows.append(row)
        _log('swap', 'start', block=bid, frm=fid, to=tgt)
        t = _time.perf_counter()
        try:
            out = swap_block(G, bid, tgt, ch)
            row.update(status='PARTIAL' if out['partial'] else ('UPDATED_WITH_WARNINGS' if out['warnings'] else 'UPDATED'),
                       newId=out.get('newId'), notes=out['notes'], warnings=out['warnings'],
                       recipe_checks=out.get('recipe_checks', []))
            if deferred:
                still = [b for b in fail if str(state(b).get('error', '')).startswith('Unknown block')]
                if still:
                    row['unsaved'] = True          # saved together once the last failing block is gone
                else:
                    notebook.save_notebook()
                    deferred = False
                    for x in rows:
                        x.pop('unsaved', None)
                    _log('failing', 'all replaced, saved')
            else:
                notebook.save_notebook()
            _log('swap', 'done', block=bid, status=row['status'], s=round(_time.perf_counter() - t, 1))
            rx = _rx()   # keep names/props current for the next swap
        except Exception as e:
            code, detail = (e.code, e.detail) if isinstance(e, SwapFail) else ('unexpected_error', repr(e)[:400])
            row.update(status='NOT_UPDATABLE', code=code, detail=detail)
            _log('swap', 'FAILED', block=bid, code=code)
            if notebook.updates_paused():
                notebook.resume_updates()
            notebook.open_notebook(_cfg['work_path'])     # back to the last checkpoint
            if deferred:
                # a failing block stays, so nothing in this file can ever be saved by the script
                row.pop('unsaved', None)
                _abort('failing_block_not_replaced',
                       'not saved: replacing the unknown block "%s" failed (%s), and nTop would ask '
                       '"Save With Failing Function" on any save' % (bid, code))
                aborted = True
        _save(dict(res, blocks=rows))
        if aborted:
            break

    # ---- values the console can't set (dropdowns, numbers in field inputs): compare the saved
    # result's recipe with the original's; only a real difference needs a manual step
    if any(r.get('recipe_checks') for r in rows):
        rx = _rx()
        for r in rows:
            for c in r.pop('recipe_checks', []) or []:
                got = recipe_value(rx, c['block'], c['k'], c['n']) if rx else None
                if got is not None and same_value(got, c['expected']):
                    continue
                r.setdefault('notes', []).append(
                    'MANUAL: set "%s" to %s in the GUI (now %s; the console cannot set this input)'
                    % (c['input'], describe_value(c['expected']), 'unknown' if got is None else describe_value(got)))
                r['status'] = 'PARTIAL'
    for r in rows:
        r.pop('recipe_checks', None)

    # an "auto" upgrade only counts if the old identifier is really gone from the saved file;
    # otherwise it lives somewhere the live graph doesn't show (embedded custom-block copy, cache)
    if any(r['status'] == 'AUTO_UPDATED' for r in rows):
        with open(_cfg['work_path'], 'rb') as f:
            _after = f.read().decode('latin-1')
        for r in rows:
            if r['status'] == 'AUTO_UPDATED' and r['funcId'] in _after:
                r.update(status='still_on_disk',
                         detail='old identifier is still in the saved file outside the live graph '
                                '(embedded custom-block copy or cache); check custom blocks in the GUI')
        del _after

    st = [r['status'] for r in rows]
    done = [s for s in st if s.startswith('UPDATED') or s in ('PARTIAL', 'AUTO_UPDATED')]
    # not_in_registry is informational (removed blocks show up in the GUI as "Invalid Block")
    failed = [s for s in st if s in ('NOT_UPDATABLE', 'no_successor', 'still_on_disk')]
    if not done and not failed:
        res['file_status'] = 'CURRENT'
    elif done and not failed and 'PARTIAL' not in st:
        res['file_status'] = 'UPDATED'
    elif done:
        res['file_status'] = 'PARTIAL'
    else:
        res['file_status'] = 'NOT_UPDATABLE'
    res['blocks'] = rows
    res['finished'] = _time.strftime('%Y-%m-%d %H:%M:%S')
    _save(res)
    _log('job', 'done', status=res['file_status'])


try:
    _main()
except Exception as _e:
    _err = {'mode': _cfg.get('mode'), 'source': _cfg.get('source_path'), 'file_status': 'ERROR',
            'error': repr(_e)[:500], 'trace': _tb.format_exc()[-2000:]}
    _save(_err)
    _log('job', 'FAILED', error=repr(_e)[:200])
print('NBV_DONE', _cfg['result_path'])
