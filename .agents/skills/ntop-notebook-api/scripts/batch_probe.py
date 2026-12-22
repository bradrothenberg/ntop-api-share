# TEMPORARY workaround: remove once list values can be set and read directly.
# See references/batch-probing.md.
#
# Evaluate a field at many points in one round trip. Run inside the nTop Python console:
#   .\ntc.ps1 -File batch_probe.py            # defines the functions (-Lines run before -File,
#   .\ntc.ps1 -Lines "v = batch_probe('My Body', pts)"   # so call them in a later session)
#   batch_probe(body_id, points)                  # file route (default): CSV in/out via temp files
#   batch_probe(body_id, points, route='text')    # text route: no files, small sets only; it
#                                                 # stores the list in the notebook and slows the UI
#   batch_probe_remove()                          # delete the chains batch_probe added
#
# body_id: a named variable holding an implicit body or scalar field (fan-out rule: a raw block
# id that already feeds something can silently drop the extra connection).
# points: (x, y, z) in mm. Returns field values in the same order, in mm for a length field.
# The file route reads SI base units and multiplies by `scale` (default 1000, metres to mm):
# pass scale=1 for a unitless field (a sin, a ratio) or to keep SI. The text route reads
# values in mm (Reference 1 mm), so it suits length fields only.
# One helper chain per route is built on first use and shared by every body: each call rewires
# its field input to body_id when it points elsewhere (or at a body that was deleted and
# recreated), so probing many bodies costs one build, not one per body. The blocks are named
# 'BP ...' so they're easy to spot and remove.

import os as _os, re as _re, tempfile as _tempfile, time as _time


def _bp_exists(block_id):
    try:
        notebook.block_state(block_id)
        return True
    except Exception:
        return False


def _bp_add(section):
    sec = section or notebook.list_sections()[0]['id']

    def add(f):
        b = notebook.add_block(f, sec)['id']
        try:
            notebook.set_block_visibility(b, False)
        except Exception:
            pass
        return b
    return add


def _bp_top_ids():
    return {b['id'] for s in notebook.list_sections() for b in notebook.list_blocks(s['id'])}


def _bp_build(build, *args):
    """Run a helper-chain build; if it fails partway, delete every top-level block it added."""
    before = _bp_top_ids()
    try:
        return build(*args)
    except Exception:
        for b in _bp_top_ids() - before:
            try:
                notebook.delete_variable(b)
            except Exception:
                try:
                    notebook.delete_block(b)
                except Exception:
                    pass
        raise


def _bp_src(block_id, input_name):
    try:
        return notebook.get_block_input_meta(block_id, input_name).get('blockId')
    except Exception:
        return None


def _bp_point_at(ev, body_id):
    """Wire the shared evaluate_field to body_id unless it already reads from it. Returns True
    if it rewired."""
    if _bp_src(ev, 'Scalar Field') == body_id:
        return False
    notebook.connect_block_property(body_id, '', ev, 'Scalar Field')
    return True


# ---- text route ------------------------------------------------------------------------------
# X/Y/Z as comma-separated text -> split_text -> scalar_from_text (list-processes to list<real>)
# -> x 1 mm -> point (-> list<point>) -> evaluate_field -> text_from_scalar (Reference 1 mm,
# Precision 17) -> concatenate -> text, read with get_block_input.

_BPT = {'X': 'BP X', 'Y': 'BP Y', 'Z': 'BP Z', 'out': 'BP Out', 'ev': 'BP Text Field'}


def _bpt_ensure(body_id, section=None):
    if all(_bp_exists(n) for n in _BPT.values()):
        return _BPT
    add = _bp_add(section)
    pt = add('point<real,real,real>')
    for ax in 'XYZ':
        sp = add('split_text<text,text,bool>')
        notebook.set_block_input(sp, 'Delimiter', ',')
        notebook.set_block_input(sp, 'Text', '0')
        num = add('scalar_from_text<text>')
        notebook.connect_block_property(sp, '', num, 'Text')
        mul = add('multiply<real,real>')                      # scalar_from_text is unitless
        notebook.connect_block_property(num, '', mul, 'Operand A')
        notebook.set_block_input(mul, 'Operand B', 1.0, 'mm')
        notebook.connect_block_property(mul, '', pt, ax)
        notebook.add_variable(_BPT[ax], sp)
    ev = add('evaluate_field<real_field,list<point>>')
    notebook.connect_block_property(body_id, '', ev, 'Scalar Field')
    notebook.connect_block_property(pt, '', ev, 'Points')
    ts = add('text_from_scalar<real,real,integer>')
    notebook.connect_block_property(ev, '', ts, 'Value')
    notebook.set_block_input(ts, 'Reference', 1.0, 'mm')
    notebook.set_block_input(ts, 'Precision', 17)
    cat = add('concatenate<list<text>,text>')
    notebook.connect_block_property(ts, '', cat, 'Text')
    notebook.set_block_input(cat, 'Delimiter', ',')
    notebook.add_variable(_BPT['out'], cat)
    notebook.add_variable(_BPT['ev'], ev)                     # named last, so the wires above stay
    return _BPT


def _bpt_probe(body_id, points, section):
    names = _bp_build(_bpt_ensure, body_id, section)
    cols = [','.join(repr(float(p[i])) for p in points) for i in range(3)]
    with notebook.paused_updates():                           # ~10x slower without this
        _bp_point_at(names['ev'], body_id)
        for ax, txt in zip('XYZ', cols):
            notebook.set_block_input(names[ax], 'Text', txt)
    st = notebook.block_state(names['out'])
    if st.get('buildState') != 'e_OK':
        raise RuntimeError('batch probe did not build: %r' % st)
    return [float(v) for v in notebook.get_block_input(names['out'], 'Input').split(',')]


# ---- file route ------------------------------------------------------------------------------
# CSV x,y,z -> import_points -> evaluate_field + point_map -> export_point_map -> CSV x,y,z,value.
# file_path inputs can't be set, so a connected core.var<text> holds each path. 'BP Length Unit'
# (mm) feeds both unit_length_enum inputs: set directly on 6.6+, seeded by a one-variable recipe
# on older builds, which refuse enums. export_point_map writes values in metres, hence x1000.

_BP_UNIT = 'BP Length Unit'
_BP_UNIT_RECIPE = ('{"body": [{"contents": {"type": "unit_length_enum", "value": {"id": "mm"}}, '
                   '"id": "inst1", "name": "%s", "type": "unit_length_enum", "variable": true}], '
                   '"description": "", "displayname": "", "inputs": [], "namespaces": [], '
                   '"name": "bp_length_unit", "version": [1, 0, 0]}' % _BP_UNIT)
_BPF = {'imp': 'BP Import', 'out': 'BP Export', 'ev': 'BP Field'}
_BP_TOGGLE = [1]


def _bpf_names(body_id=None):
    """Names of a file-route chain: the shared one (body_id None), or a chain of its own for
    body_id. Per-body chains are for callers that probe several bodies with one points file in a
    single rebuild (other skills' helpers import these); batch_probe uses the shared
    chain."""
    if body_id is None:
        return _BPF
    return {'imp': 'BP %s Import' % body_id, 'out': 'BP %s Export' % body_id}


def _bp_unit_var(section, stem):
    """Make 'BP Length Unit' = mm. nTop 6.6+ sets the enum directly; older builds refuse enums,
    so there a one-variable recipe seeds it."""
    v = None
    try:
        v = _bp_add(section)('core.var<unit_length_enum>')
        notebook.set_block_input(v, 'Input', 'mm')
        notebook.rename_variable(v, _BP_UNIT)
        return
    except Exception:
        if v and _bp_exists(v):
            notebook.delete_block(v)
    rp = stem + '_unit.json'
    with open(rp, 'w') as fh:
        fh.write(_BP_UNIT_RECIPE)
    notebook.import_recipe(rp)
    try:
        notebook.set_block_visibility(_BP_UNIT, False)
    except Exception:
        pass


def _bpf_ensure(body_id, workdir, section=None, shared=False):
    """Build the file-route chain for body_id if it's missing; returns its names. shared=True
    builds the one chain batch_probe rewires per body; otherwise the chain is body_id's own."""
    names = _bpf_names(None if shared else body_id)
    if all(_bp_exists(n) for n in names.values()):
        return names
    _os.makedirs(workdir, exist_ok=True)
    stem = _os.path.join(workdir, 'bp' if shared else _re.sub(r'[^A-Za-z0-9]+', '_', body_id))
    if not _bp_exists(_BP_UNIT):
        _bp_unit_var(section, stem)
    with open(stem + '_in0.csv', 'w') as fh:
        fh.write('0.0,0.0,0.0\n')
    add = _bp_add(section)
    pin = add('core.var<text>')
    notebook.set_block_input(pin, 'Input', stem + '_in0.csv')
    ip = add('import_points<file_path,unit_length_enum>')
    notebook.connect_block_property(pin, '', ip, 'Path')
    notebook.connect_block_property(_BP_UNIT, '', ip, 'Units')
    imp = notebook.add_variable(names['imp'], ip)['id']       # feeds two inputs
    ev = add('evaluate_field<real_field,list<point>>')
    notebook.connect_block_property(body_id, '', ev, 'Scalar Field')
    notebook.connect_block_property(imp, '', ev, 'Points')
    pm = add('point_map<list<point>,list<real>>')
    notebook.connect_block_property(imp, '', pm, 'Points')
    notebook.connect_block_property(ev, '', pm, 'Values')
    xp = add('export_point_map<file_path,real_point_map,unit_length_enum>')
    pout = add('core.var<text>')
    notebook.set_block_input(pout, 'Input', stem + '_out.csv')
    notebook.connect_block_property(pout, '', xp, 'Path')
    notebook.connect_block_property(pm, '', xp, 'Point Map')
    notebook.connect_block_property(_BP_UNIT, '', xp, 'Units')
    notebook.add_variable(names['out'], xp)
    if 'ev' in names:
        notebook.add_variable(names['ev'], ev)                # named last, so the wires above stay
    return names


def _bpf_probe(body_id, points, section, workdir, timeout, scale):
    workdir = workdir or _os.path.join(_tempfile.gettempdir(), 'ntop_batch_probe')
    names = _bp_build(_bpf_ensure, body_id, workdir, section, True)
    pin = _bp_src(names['imp'], 'Path')
    pout = _bp_src(names['out'], 'Path')
    fout = notebook.get_block_input(pout, 'Input')
    k = _BP_TOGGLE[0] = 1 - _BP_TOGGLE[0]                     # alternate input files
    fin = _re.sub(r'_in\d\.csv$', '', notebook.get_block_input(pin, 'Input')) + '_in%d.csv' % k
    with open(fin, 'w') as fh:
        fh.write('\n'.join('%r,%r,%r' % (float(p[0]), float(p[1]), float(p[2])) for p in points) + '\n')
    if _os.path.exists(fout):
        _os.remove(fout)
    t0 = _time.time()
    with notebook.paused_updates(notebook.PauseMode.e_BUILDS):   # one rebuild for rewire + points
        _bp_point_at(names['ev'], body_id)
        notebook.set_block_input(pin, 'Input', fin)
    st = notebook.block_state(names['out'])                   # pull the export before reading
    if st.get('buildState') != 'e_OK':
        raise RuntimeError('batch probe did not build: %r. If the body was edited heavily, '
                           'batch_probe_remove() and probe again to rebuild the chain.' % st)
    while True:                                               # guard against a half-written file
        try:
            with open(fout) as fh:
                rows = [l for l in fh.read().splitlines() if l.strip()]
            if len(rows) == len(points):
                return [float(r.split(',')[3]) * scale for r in rows]
        except (OSError, ValueError, IndexError):
            pass
        if _time.time() - t0 > timeout:
            raise RuntimeError('export file never reached %d rows' % len(points))
        _time.sleep(0.005)


# ---- public ----------------------------------------------------------------------------------

def batch_probe(body_id, points, route='file', section=None, workdir=None, timeout=60.0, scale=1000.0):
    """Evaluate body_id's field at each (x, y, z) in mm; returns a list of floats (mm for a length
    field; on the file route, the SI value times scale)."""
    if not points:
        return []
    if route not in ('text', 'file'):
        raise ValueError("route must be 'text' or 'file'")
    if not _bp_exists(body_id):
        raise ValueError('no block or variable named %r in the open notebook' % body_id)
    if route == 'text':
        vals = _bpt_probe(body_id, points, section)
    else:
        vals = _bpf_probe(body_id, points, section, workdir, timeout, scale)
    if len(vals) != len(points):
        raise RuntimeError('expected %d values, got %d' % (len(points), len(vals)))
    return vals


def batch_probe_remove(body_id=None):
    """With no argument, delete the shared chains batch_probe built (both routes). With body_id,
    delete only that body's own chains (per-body chains from _bpf_ensure, and those earlier
    versions of this script built). 'BP Length Unit' goes too once no file-route chain is left.
    Connected plain blocks were absorbed into their consumers and go with the named variables;
    the file route's two core.var<text> path holders are variables themselves, so they're looked
    up and deleted too."""
    if body_id is None:
        names = [_BPT['out'], _BPT['ev'], _BPT['X'], _BPT['Y'], _BPT['Z'], _BPF['out'], _BPF['ev'], _BPF['imp']]
    else:
        p = 'BP %s ' % body_id
        names = [p + 'Out', p + 'X', p + 'Y', p + 'Z', p + 'Export', p + 'Import']
    paths = [_bp_src(n, 'Path') for n in names if n.endswith(('Export', 'Import')) and _bp_exists(n)]
    for n in names + paths:
        if n and _bp_exists(n):
            notebook.delete_variable(n)
    others = [v['id'] for v in notebook.list_variables()
              if v['id'].startswith('BP ') and v['id'].endswith(('Import', 'Export'))]
    if not others and _bp_exists(_BP_UNIT):
        notebook.delete_variable(_BP_UNIT)
