# Read-only summary of an open nTop notebook, one line per top-level block.
# Run inside the nTop Python console. Over SSH:  .\ntc.ps1 -File summarize_graph.py
# Typed into the panel:  exec(open("<path>/summarize_graph.py").read())
# @Name = reference to a named variable, OR TO ONE OF ITS PROPERTIES: the API reports a
# property wire (Height.negative, GCS.yz plane) exactly like a plain one, with the source's own
# value (checked on 6.5.3: a wire from a 10 mm variable's `negative` reads 10, not -10).
# <wired, unreadable> = the input is wired, but the API can't say from what: a property of a
# differently typed source (a point's x), or a list feeding a scalar input (list processing).
# <file_path>, <real_field>, ... = a value the API can't read back; it may be set or unset. A
# real_field holding a number reads back on 6.6+, so there <real_field> means a computed field or
# unset. Before 6.6 enums weren't readable either and show as <blend_enum>, ...
# None = a readable type that is empty: real, integer, bool, text, point, vector, or (6.6+) an
# enum, whose metadata lists options.

_vars = {v['id']: v for v in notebook.list_variables()}
_READABLE = {'real', 'integer', 'bool', 'text', 'point', 'vector'}

def _fmt(v):
    if isinstance(v, float): return '%.6g' % v
    if isinstance(v, (list, tuple)): return '(' + ', '.join(_fmt(x) for x in v) + ')'
    return repr(v)

def _value(m):
    readable = m.get('type') in _READABLE or 'options' in m
    if m.get('value') is None and not readable:
        return '<%s>' % m.get('type')
    return _fmt(m.get('value'))

def _expr(bid, depth=0):
    if depth > 6: return bid + '(...)'
    parts = []
    for i in notebook.list_block_inputs(bid):
        if i['isReturnValue']: continue
        try:
            m = notebook.get_block_input_meta(bid, i['name'])
        except Exception as e:
            msg = str(e)
            parts.append('%s=%s' % (i['name'], '<wired, unreadable>' if ' is not a' in msg
                                    else '<error: %s>' % msg.splitlines()[0][:60]))
            continue
        if m.get('type') == 'block':
            src = m['blockId']
            parts.append('%s=%s' % (i['name'], '@' + src if src in _vars else _expr(src, depth + 1)))
        else:
            parts.append('%s=%s' % (i['name'], _value(m)))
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
