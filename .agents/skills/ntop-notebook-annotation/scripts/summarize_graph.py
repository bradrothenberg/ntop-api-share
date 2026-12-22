# Read-only summary of an open nTop notebook, one line per top-level block.
# Run inside the nTop Python console:  exec(open("<path>/summarize_graph.py").read())
# @Name = reference to a named variable. Property references (e.g. Height.negative,
# GCS.yz plane) show as the plain source and report the source's value - see SKILL.md step 2.
# <RuntimeError> usually means a property reference the API cannot read.

_vars = {v['id']: v for v in notebook.list_variables()}

def _fmt(v):
    if isinstance(v, float): return '%.6g' % v
    if isinstance(v, (list, tuple)): return '(' + ', '.join(_fmt(x) for x in v) + ')'
    return repr(v)

def _expr(bid, depth=0):
    if depth > 6: return bid + '(...)'
    parts = []
    for i in notebook.list_block_inputs(bid):
        if i['isReturnValue']: continue
        try:
            m = notebook.get_block_input_meta(bid, i['name'])
        except Exception as e:
            parts.append('%s=<%s>' % (i['name'], type(e).__name__)); continue
        if m.get('type') == 'block':
            src = m['blockId']
            parts.append('%s=%s' % (i['name'], '@' + src if src in _vars else _expr(src, depth + 1)))
        else:
            parts.append('%s=%s' % (i['name'], _fmt(m.get('value'))))
    return '%s(%s)' % (bid, ', '.join(parts))

for _s in notebook.list_sections():
    print('## %s [%s]' % (_s['name'], _s['id']))
    for _b in notebook.list_blocks(_s['id']):
        if _b['funcId'] == 'floating_comment':
            print('  # ' + notebook.get_floating_comment(_b['id']).splitlines()[0][:80]); continue
        _st = notebook.block_state(_b['id'])['buildState']
        _c = notebook.get_block_comment(_b['id'])
        _v = _vars.get(_b['id'])
        _f = (_v['blockFuncId'] or _v['funcId']) if _v else _b['funcId']
        print('  %s  {%s} %s%s' % (_b['id'], _f, _st, '  [commented]' if _c else ''))
        print('    = ' + _expr(_b['id']))
