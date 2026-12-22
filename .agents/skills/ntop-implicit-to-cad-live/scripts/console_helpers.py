# Runs INSIDE the nTop Python console (loaded once per session by oracle.Console).
# Field probes go through the file route of batch_probe.py (ntop-notebook-api skill):
# CSV of points in -> import points -> evaluate the field -> export -> CSV out.
# The probe blocks are built once per body and reused; only the path of the points file changes.
import os as _os, json as _json


def b2c_init(batch_probe_path):
    """Load batch_probe.py into the console's namespace."""
    exec(compile(open(batch_probe_path, encoding='utf-8').read(), batch_probe_path, 'exec'), globals())
    missing = [n for n in ('_bp_build', '_bpf_ensure', '_bpf_names', 'batch_probe_remove') if n not in globals()]
    if missing:
        raise RuntimeError('this batch_probe.py does not define %s: the probe chain must be adapted to it' % missing)


def b2c_setup(bodies, workdir):
    """Make sure a probe chain exists for each body. Returns {body: path of its export file}."""
    out = {}
    for b in bodies:
        names = _bp_build(_bpf_ensure, b, workdir, None)
        pout = notebook.get_block_input_meta(names['out'], 'Path')['blockId']
        out[b] = notebook.get_block_input(pout, 'Input')
    return out


def b2c_probe(bodies, fin):
    """Point every body's probe chain at the points file 'fin' and wait for the exports."""
    pins, outs = [], {}
    for b in bodies:
        names = _bpf_names(b)
        pins.append(notebook.get_block_input_meta(names['imp'], 'Path')['blockId'])
        pout = notebook.get_block_input_meta(names['out'], 'Path')['blockId']
        fout = notebook.get_block_input(pout, 'Input')
        if _os.path.exists(fout):
            _os.remove(fout)
        outs[b] = fout
    with notebook.paused_updates():
        for p in pins:
            notebook.set_block_input(p, 'Input', fin)
    for b in bodies:
        st = notebook.block_state(_bpf_names(b)['out'])
        if st.get('buildState') != 'e_OK':
            raise RuntimeError('probe of %r did not build: %r' % (b, st))
    return outs


def b2c_remove(bodies):
    """Delete the probe blocks of these bodies (do this when the build is finished, and whenever a
    probed body was deleted and recreated: its chain can stay dirty otherwise)."""
    for b in bodies:
        batch_probe_remove(b)


def b2c_say(obj):
    print('@@' + _json.dumps(obj))
