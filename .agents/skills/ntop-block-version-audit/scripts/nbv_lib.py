# Helpers for ntop-block-version-audit. Runs INSIDE nTop's Python Console, where
# `notebook` is already bound. Loaded by nbv_run.py; not meant to be sent on its own.
import json
import os
import re
import time

ID_RE = re.compile(r'^(?P<base>[^\[]+?)(?:\[(?P<ver>[0-9]+(?:\.[0-9]+)*)\])?$')
# Containers, variables, comments and custom-block instances are not versioned blocks.
SKIP_PREFIXES = ('core.', 'var<', 'list<', 'user_func_', 'floating_comment')
PLAIN_TYPES = ('real', 'integer', 'bool', 'text', 'point', 'vector')


# ---------------------------------------------------------------- identifiers
def parse_id(fid):
    """'boolean_union<a,b>[5.44.0]' -> ('boolean_union<a,b>', (5, 44, 0)). Unversioned -> (0,)."""
    m = ID_RE.match(fid or '')
    if not m:
        return fid, (0,)
    v = m.group('ver')
    return m.group('base'), (tuple(int(x) for x in v.split('.')) if v else (0,))


def ver_str(t):
    return 'unversioned' if t == (0,) else '.'.join(str(x) for x in t)


def is_skipped(fid):
    return (not fid) or fid.startswith(SKIP_PREFIXES)


def build_registry(ids):
    """{base: {version_tuple: identifier}} for every versionable identifier."""
    reg = {}
    for fid in ids:
        if is_skipped(fid):
            continue
        base, ver = parse_id(fid)
        reg.setdefault(base, {})[ver] = fid
    return reg


def newest_same_overload(reg, fid):
    """Highest version of the same overload (same base signature), or None if unknown."""
    base, _ = parse_id(fid)
    vs = reg.get(base)
    return vs[max(vs)] if vs else None


class ReleaseTable:
    """Wraps a release_<ver>.json (format: references/release-table.md)."""

    def __init__(self, path):
        self.changes = []
        if path and os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                self.changes = json.load(f).get('changes', [])

    def match(self, fid):
        base, ver = parse_id(fid)
        for c in self.changes:
            if fid in c.get('from', []):
                return c
            if c.get('from_base') == base and c.get('to'):
                _, to_ver = parse_id(c['to'])
                if parse_id(c['to'])[0] != base or ver < to_ver:
                    return c
        return None


def plan_target(fid, reg, release, mode):
    """Decide what an existing block should become. Returns (target_fid, change, reason) or None."""
    if is_skipped(fid):
        return None
    if mode in ('release', 'both'):
        c = release.match(fid)
        if c:
            if not c.get('to'):
                return (None, c, 'release_no_successor')
            return (c['to'], c, 'release_table')
    if mode in ('registry', 'both'):
        newest = newest_same_overload(reg, fid)
        if newest is None:
            return (None, None, 'not_in_registry')
        if parse_id(newest)[1] > parse_id(fid)[1]:
            return (newest, None, 'newer_version_in_registry')
    return None


# ---------------------------------------------------------------- recipe (read-only)
# Before nTop 6.6 the live API cannot read enum inputs (Blend Type, ...), and it never says which property a wire
# uses (Body.bounding box). An exported recipe has both, keyed by the same names the console
# uses as block ids, with inputs in list_block_inputs() order. Read only; never imported.
def recipe_index(path):
    """Export the open notebook's recipe to `path`; return ({name: node}, {inst_id: name})."""
    notebook.export_as_recipe(path, True)
    if not path.endswith('.json'):
        path += '.json'
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    by_name, by_inst = {}, {}

    def walk(o):
        if isinstance(o, dict):
            if 'name' in o and 'id' in o and ('func' in o or 'contents' in o):
                by_name.setdefault(o['name'], o)
                by_inst[o['id']] = o['name']
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    return by_name, by_inst


def recipe_inputs(rx, bid, n_inputs, func=None):
    """The recipe's positional inputs for block `bid`, or None if they can't be aligned
    (unknown name, different function - a stale recipe - or a different input count)."""
    if not rx:
        return None
    e = rx[0].get(bid)
    if e and 'contents' in e and 'inputs' not in e:
        e = e['contents']
    if not e or (func and e.get('func') and e['func'] != func):
        return None
    ins = e.get('inputs')
    return ins if isinstance(ins, list) and len(ins) == n_inputs else None


def recipe_value(rx, bid, k, n_inputs):
    """Raw recipe value of input k ({'enum': 0}, {'val': 0.5, 'units': {...}}, ...) or None."""
    ins = recipe_inputs(rx, bid, n_inputs)
    if ins is None or not isinstance(ins[k], dict):
        return None
    v = ins[k].get('value')
    return v if isinstance(v, dict) else None


def same_value(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    return _close(a, b)


# Recipe numbers are SI (checked on 6.4.3: 2 mm -> 0.002, 1 in -> 0.0254, 90 deg -> 1.5708).
SI_TO_DISPLAY = {(): (1.0, ''), (('length', 1),): (1000.0, 'mm'), (('angle', 1),): (57.29577951308232, 'deg')}


def recipe_number(v):
    """{'val': 0.001, 'units': {'length': 1}} -> (1.0, 'mm'); None if not a plain number we can convert."""
    if not isinstance(v, dict) or 'val' not in v or not isinstance(v['val'], (int, float)):
        return None
    key = tuple(sorted((v.get('units') or {}).items()))
    if key not in SI_TO_DISPLAY:
        return None
    f, unit = SI_TO_DISPLAY[key]
    return (round(v['val'] * f, 12), unit)


def describe_value(v):
    if 'enum' in v:
        return 'option #%s' % v['enum']
    if 'val' in v:
        n = recipe_number(v)
        if n:
            return ('%g %s' % n).strip()
        u = v.get('units') or {}
        dims = '*'.join('%s^%s' % (k, p) if p != 1 else k for k, p in u.items()) or 'unitless'
        return '%s (SI, dimension %s)' % (v['val'], dims)
    if 'expression' in v:
        return 'expression "%s"' % v['expression']
    return json.dumps(v)


# ---------------------------------------------------------------- graph walk
def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception:
        return None


def walk_graph(rx=None):
    """Walk the open buffer (notebook or open custom block). `rx` = recipe_index() result.

    nodes[id] = {id, funcId, section, kind, owner, ownerInput, inputs{name: info}}
      kind: 'top' (top-level block), 'var' (variable), 'var_inner' (block a variable wraps),
            'nested' (block sitting inside another block's input)
      inputs info kind: 'literal' | 'empty' | 'opaque' | 'ref' | 'owned' | 'unreadable'
    refs[src_id] = [(target_id, input_name), ...] for wires that reference src
    """
    vars_ = {v['id']: v for v in notebook.list_variables()}
    top = {}
    for s in notebook.list_sections():
        for b in notebook.list_blocks(s['id']):
            if b['funcId'] != 'floating_comment':
                top[b['id']] = (s['id'], b.get('name', b['id']))
    nodes, refs = {}, {}

    def visit(bid, section, kind, owner=None, owner_input=None):
        if bid in nodes:
            return
        node = dict(id=bid, funcId=_safe(notebook.get_block_func_id, bid), section=section,
                    kind=kind, owner=owner, ownerInput=owner_input, inputs={})
        nodes[bid] = node
        if bid in vars_:
            inner = _safe(notebook.get_block_inside_variable, bid)
            if inner and (inner['id'] in vars_ or inner['id'] in top):
                # the variable only REFERENCES another variable/block (e.g. Mesh_13 = Intersected[0]);
                # it's a consumer of that one, not its owner. The property chain ("[0]") is only in the recipe.
                props = ''
                e = rx[0].get(bid) if rx else None
                c = (e or {}).get('contents') or {}
                if isinstance(c, dict) and c.get('props'):
                    props = '.'.join(c['props'])
                vin = next((i['name'] for i in (_safe(notebook.list_block_inputs, bid) or []) if not i['isReturnValue']), 'Input')
                refs.setdefault(inner['id'], []).append((bid, vin, props))
                node['refersTo'] = inner['id']
            elif inner:
                visit(inner['id'], section, 'var_inner', bid, None)
            return
        try:
            decl = notebook.list_block_inputs(bid)
        except Exception as e:
            node['error'] = str(e)[:200]
            return
        params = [i for i in decl if not i['isReturnValue']]
        node['outType'] = next((i['type'] for i in decl if i['isReturnValue']), None)
        rins = recipe_inputs(rx, bid, len(params), node['funcId'])
        for k, i in enumerate(params):
            name, info = i['name'], {'declType': i['type']}
            ri = rins[k] if rins else {}
            ri = ri if isinstance(ri, dict) else {}
            if ri.get('props') and ri.get('ref', {}).get('id') in rx[1]:
                # property reference: the live API can't name the property, the recipe can
                src = rx[1][ri['ref']['id']]
                info.update(kind='ref', src=src, props='.'.join(ri['props']), type='block')
                refs.setdefault(src, []).append((bid, name, info['props']))
                node['inputs'][name] = info
                continue
            try:
                m = notebook.get_block_input_meta(bid, name)
            except Exception as e:
                # unset optional inputs raise too (e.g. Protrusion Tolerance on intersect_meshes 6.3.0);
                # if the recipe shows nothing stored there, it is simply empty
                info.update(kind='empty' if (rins is not None and not ri) else 'unreadable', error=str(e)[:200])
                node['inputs'][name] = info
                continue
            if isinstance(ri.get('value'), dict):
                info['recipe_value'] = ri['value']   # covers dropdowns and numbers in field inputs
            if m.get('type') == 'block':
                src = m['blockId']
                info['src'] = src
                info['value'] = m.get('value') if _jsonable(m.get('value')) else None
                if src in vars_ or src in top:
                    info['kind'] = 'ref'
                    refs.setdefault(src, []).append((bid, name, ''))
                else:
                    info['kind'] = 'owned'
                    visit(src, section, 'nested', bid, name)
            else:
                v = m.get('value')
                if v is None:
                    info['kind'] = 'empty' if m.get('type') in PLAIN_TYPES else 'opaque'
                    if rins is not None and not ri:
                        info['kind'] = 'empty'   # the recipe shows nothing stored in this input
                else:
                    info.update(kind='literal', value=v if _jsonable(v) else repr(v),
                                units=m.get('units', ''))
                info['type'] = m.get('type')
            node['inputs'][name] = info

    for bid, (sid, _) in top.items():
        visit(bid, sid, 'var' if bid in vars_ else 'top')
    for vid in vars_:
        visit(vid, None, 'var')
    for bid, (sid, name) in top.items():
        nodes[bid]['name'] = name
    return {'nodes': nodes, 'refs': refs, 'vars': set(vars_), 'top': set(top)}


def _jsonable(v):
    return isinstance(v, (int, float, str, bool, list, tuple)) or v is None


def top_ancestor(G, bid):
    n = G['nodes'][bid]
    while n['owner'] is not None and n['owner'] in G['nodes']:
        n = G['nodes'][n['owner']]
    return n['id']


def state(bid):
    s = _safe(notebook.block_state, bid)
    return s if s else {'buildState': 'e_MISSING'}


# ---------------------------------------------------------------- swapping
class SwapFail(Exception):
    def __init__(self, code, detail=''):
        Exception.__init__(self, code)
        self.code, self.detail = code, str(detail)[:400]


PLACEHOLDER_RE = re.compile(r'^Input (\d+) \(')


def map_inputs(old_inputs, new_names, change):
    """old input name -> new input name (None = no home on the new block).
    A block whose function is gone reports placeholder inputs ("Input 0 (Mesh List_9)",
    "Input 1 (unknown)"); those map by position."""
    explicit = (change or {}).get('input_map', {})
    lower = {n.lower(): n for n in new_names}
    out = {}
    for o in old_inputs:
        m = PLACEHOLDER_RE.match(o)
        if m and o not in explicit:
            k = int(m.group(1))
            out[o] = new_names[k] if k < len(new_names) else None
        elif o in explicit:
            out[o] = explicit[o]
        elif o in new_names:
            out[o] = o
        else:
            out[o] = lower.get(o.lower())
    return out


def _set_literal(nid, name, info, notes):
    """Set a literal value. (A core.var<real> wrapper can feed a *_field input, but it stays a
    top-level block the original didn't have, so it's not used: such values are compared via
    the recipe instead.)"""
    try:
        notebook.set_block_input(nid, name, info['value'], info.get('units') or '')
    except Exception as e:
        notes.append('MANUAL: set "%s" = %r %s (console refused: %s)'
                     % (name, info['value'], info.get('units') or '', str(e)[:120]))
        raise _Partial()


class _Partial(Exception):
    pass


def _close(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        return all(_close(x, y) for x, y in zip(a, b))
    return a == b


def swap_block(G, old_id, target_fid, change):
    """Replace one block with `target_fid`, rewire it in place, verify. Raises SwapFail.
    Returns a dict of notes/warnings. Caller handles checkpoint and rollback."""
    node = G['nodes'][old_id]
    kind = node['kind']
    out = {'notes': [], 'warnings': [], 'partial': False}
    if kind == 'var':
        raise SwapFail('is_variable', 'variables wrap blocks; swap the wrapped block instead')
    for name, info in node['inputs'].items():
        if info['kind'] == 'unreadable':
            raise SwapFail('input_unreadable', '%s: %s' % (name, info.get('error')))
    # A block whose function this build doesn't have (removed overload, missing toolkit) lists
    # no inputs at all, so a swap would silently reset every input to its default.
    st0 = state(old_id)
    if not node['inputs'] and (str(st0.get('error', '')).startswith('Unknown block') or node.get('outType') is None):
        raise SwapFail('orphan_block', 'the console cannot see this block\'s inputs (%s); replace it in the GUI'
                       % (st0.get('error', st0['buildState'])[:120]))

    anchor = top_ancestor(G, old_id)
    section = G['nodes'][anchor]['section'] or ''
    # who depends on this block, to rewire and to check afterwards
    if kind == 'top':
        consumers = list(G['refs'].get(old_id, []))
    elif kind == 'var_inner':
        consumers = list(G['refs'].get(node['owner'], []))
    else:
        consumers = [(node['owner'], node['ownerInput'], '')]
    # consumers are (target, input, property chain); '' = the block itself
    watch = sorted({anchor} | {c[0] for c in consumers})
    # A variable-wrapped block can only be swapped by recreating the variable (the console refuses
    # to clear or refill a variable's slot), which means re-pointing everything that references it.
    # List-item references (Splits[0]) can't be created through the console at all, so stop early.
    if kind == 'var_inner':
        items = sorted({'"%s"' % c[0] for c in consumers if str(c[2]).startswith('[')})
        if items:
            raise SwapFail('list_item_reference',
                           'variable "%s" is used by list-item references (e.g. "%s"[0]) from %s; the console '
                           'cannot recreate those, so swapping would empty them'
                           % (node['owner'], node['owner'], ', '.join(items[:6])))
    # safety net: every variable that holds something now must still hold something afterwards
    vars_before = {v['id']: v['blockFuncId'] for v in notebook.list_variables()}
    before = {b: state(b)['buildState'] for b in watch}
    before_self = state(old_id)['buildState']
    old_out = _safe(notebook.get_block_output_meta, old_id) or {}
    old_vis = _safe(notebook.get_block_visibility, old_id)
    old_comment = _safe(notebook.get_block_comment, old_id) or ''

    with notebook.paused_updates():
        try:
            new = notebook.add_block(target_fid, section)
        except Exception as e:
            raise SwapFail('add_block_failed', e)
        nid = new['id']
        out['newId'] = nid
        _safe(notebook.set_block_visibility, nid, False)
        new_decl = [i for i in notebook.list_block_inputs(nid) if not i['isReturnValue']]
        new_names = [i['name'] for i in new_decl]
        imap = map_inputs(node['inputs'], new_names, change)
        drop_ok = set((change or {}).get('drop_inputs_ok', []))
        for oname, info in node['inputs'].items():
            nname = imap.get(oname)
            if info['kind'] in ('empty',):
                continue
            if nname is None:
                if oname in drop_ok:
                    out['warnings'].append('dropped input "%s" (allowed by release table)' % oname)
                    continue
                _cleanup(nid)
                raise SwapFail('input_dropped', '"%s" has a value but no matching input on %s' % (oname, target_fid))
            if info['kind'] == 'opaque':
                # a number the old block hid (placeholder input, field input) going into a plain
                # number input on the new block: convert from the recipe's SI value and set it
                num = recipe_number(info.get('recipe_value'))
                ntype = next((i['type'] for i in new_decl if i['name'] == nname), None)
                if num is not None and ntype in ('real', 'real_field'):   # real_field: nTop 6.6+
                    try:
                        notebook.set_block_input(nid, nname, num[0], num[1])
                        out['notes'].append('set "%s" = %g %s from the original\'s stored value' % (nname, num[0], num[1]))
                        continue
                    except Exception:
                        pass   # fall through to the recipe comparison after the run
                if info.get('recipe_value') is not None:
                    # the console can't set it (dropdown, or a number typed into a field input);
                    # nbv_run.py compares it with the saved result's recipe after the run
                    out.setdefault('recipe_checks', []).append(dict(
                        block=nid, input=nname, k=new_names.index(nname), n=len(new_names),
                        expected=info['recipe_value']))
                else:
                    out['notes'].append('MANUAL: check "%s" (type %s) - its value cannot be read or copied by the console'
                                        % (nname, info.get('declType')))
                    out['partial'] = True
                continue
            try:
                if info['kind'] == 'literal':
                    _set_literal(nid, nname, info, out['notes'])
                else:  # ref / owned (props = property chain from the recipe, '' = the block itself)
                    notebook.connect_block_property(info['src'], info.get('props', ''), nid, nname)
                    if info['kind'] == 'ref' and info['src'] in G['top'] and info['src'] not in G['vars'] \
                            and info['src'] not in _top_ids():
                        # connecting a plain top-level block with no property moves it INTO the target
                        raise SwapFail('would_absorb_shared_block',
                                       '"%s" is a plain top-level block feeding "%s"; wiring it would move it'
                                       % (info['src'], oname))
            except _Partial:
                out['partial'] = True
            except SwapFail:
                raise
            except Exception as e:
                _cleanup(nid)
                raise SwapFail('input_copy_failed', '%s: %s' % (oname, e))
        for n in new_names:
            if n not in imap.values():
                out['warnings'].append('new input "%s" left at its default' % n)

    # put the new block where the old one was. Outside the pause on purpose: a property reference
    # ("[0]", "bounding box") can only be wired once the new block has built, and paused blocks
    # haven't ("Block ... has no property named "[0]"").
    if any(c[2] for c in consumers):
        state(nid)   # waits for the build triggered by resuming
    if True:
        try:
            if kind == 'nested':
                notebook.connect_block_property(nid, '', node['owner'], node['ownerInput'])
                _safe(notebook.delete_block, old_id)   # evicted to top level by the connect
            elif kind == 'top':
                for tgt, inp, props in consumers:
                    notebook.connect_block_property(nid, props, tgt, inp)
                    if not props and nid not in _top_ids():
                        raise SwapFail('would_absorb_shared_block',
                                       'old block is a plain top-level block used by %d block(s); '
                                       'wiring its replacement would move it inside "%s"' % (len(consumers), tgt))
                _safe(notebook.move_block, nid, old_id, True)
                notebook.delete_block(old_id)
                if old_vis is not None:
                    _safe(notebook.set_block_visibility, nid, bool(old_vis))
            elif kind == 'var_inner':
                _replace_in_variable(node['owner'], nid, old_id, consumers, G, out)
        except SwapFail:
            raise
        except Exception as e:
            raise SwapFail('rewire_failed', e)
        if old_comment:
            _safe(notebook.set_block_comment, nid, old_comment)

    # ---- verify (outside the pause, so states are real)
    vars_after = {v['id']: v['blockFuncId'] for v in notebook.list_variables()}
    emptied = sorted(v for v, f in vars_before.items() if f and not vars_after.get(v))
    if emptied:
        raise SwapFail('emptied_variable', 'the swap left %d variable(s) empty: %s'
                       % (len(emptied), ', '.join('"%s"' % v for v in emptied[:8])))
    new_id = out.get('newId')
    st = state(new_id)
    out['newState'] = st['buildState']
    if before_self in ('e_OK', 'e_WEAK') and st['buildState'] not in ('e_OK', 'e_WEAK'):
        raise SwapFail('build_failed_after_swap', st.get('error', st['buildState']))
    for b in watch:
        if b == old_id or b not in before:
            continue
        a = state(b)['buildState']
        if before[b] in ('e_OK', 'e_WEAK') and a not in ('e_OK', 'e_WEAK'):
            raise SwapFail('downstream_failed', '%s went %s -> %s %s' % (b, before[b], a, state(b).get('error', '')))
    for oname, info in node['inputs'].items():
        nname = imap.get(oname)
        if not nname or info['kind'] in ('empty', 'opaque') or info.get('props'):
            continue   # property wires can't be read back live; the build checks cover them
        m = _safe(notebook.get_block_input_meta, new_id, nname) or {}
        if info['kind'] in ('ref', 'owned') and m.get('type') != 'block':
            raise SwapFail('wire_dropped', '"%s" is empty after the swap' % nname)
        if info.get('value') is not None and m.get('value') is not None and not _close(info['value'], m['value']):
            out['warnings'].append('input "%s" reads %r, was %r' % (nname, m['value'], info['value']))
    new_out = _safe(notebook.get_block_output_meta, new_id) or {}
    if old_out.get('type') and new_out.get('type') and old_out['type'] != new_out['type']:
        out['warnings'].append('output type %s -> %s' % (old_out['type'], new_out['type']))
    if old_out.get('value') is not None and new_out.get('value') is not None and not _close(old_out['value'], new_out['value']):
        out['warnings'].append('output value changed: %r -> %r' % (old_out['value'], new_out['value']))
    return out


def _top_ids():
    return {b['id'] for s in notebook.list_sections() for b in notebook.list_blocks(s['id'])}


def _cleanup(nid):
    _safe(notebook.delete_block, nid)


def _replace_in_variable(var_id, nid, old_id, consumers, G, out):
    """Make variable `var_id` wrap `nid` instead of `old_id`, keeping its name."""
    var_in = [i['name'] for i in notebook.list_block_inputs(var_id) if not i['isReturnValue']]
    try:
        if not var_in:
            raise RuntimeError('variable reports no input slot')
        notebook.connect_block_property(nid, '', var_id, var_in[0])
        _safe(notebook.delete_block, old_id)
        return
    except Exception as e:
        out['notes'].append('direct variable reconnect refused (%s); used rename fallback' % str(e)[:100])
    tmp = var_id + '__nbv_new'
    notebook.add_variable(tmp, nid)
    for tgt, inp, props in consumers:   # blocks AND other variables that reference this one
        notebook.connect_block_property(tmp, props, tgt, inp)
    old_vis = _safe(notebook.get_block_visibility, var_id)
    notebook.delete_variable(var_id)
    notebook.rename_variable(tmp, var_id)
    if old_vis is not None:
        _safe(notebook.set_block_visibility, var_id, bool(old_vis))
    out['newId'] = var_id
