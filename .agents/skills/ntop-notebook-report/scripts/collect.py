"""Runs inside nTop's Python Console (exec'd over SSH). Walks the notebook and every
custom block definition it can open, and writes what it finds to OUT as JSON. Also
exports the notebook's recipe to RECIPE.

For each buffer (the notebook, or one custom block) it records every block id reachable
from the top level by following inputs, with the block's function id when the API gives
one (top-level blocks only). Nested blocks come back with funcId None; analyze.py fills
those in from the recipe, which is the one thing the recipe is used for.

Set OUT and RECIPE before exec'ing.
"""
import json


def _close_all():
    if notebook.current_open_custom_block()['name']:
        notebook.close_current_open_custom_block()


def _open(path):
    _close_all()
    for name in path:
        notebook.open_custom_block(name)


def _buffer():
    """Every reachable block id -> {funcId, section, top}. A nested block belongs to
    the section of the top-level block it was first reached from."""
    sections, top, comments = notebook.list_sections(), {}, {}
    for s in sections:
        comments[s['name']] = 0
        for b in notebook.list_blocks(s['id']):
            if b['funcId'] == 'floating_comment':
                comments[s['name']] += 1
            else:
                top[b['id']] = (b['funcId'], s['name'])
    blocks = {bid: {'funcId': f, 'section': s, 'top': True} for bid, (f, s) in top.items()}
    for s in sections:
        stack = [bid for bid, (_, sec) in top.items() if sec == s['name']]
        visited = set()
        while stack:
            bid = stack.pop()
            if bid in visited:
                continue
            visited.add(bid)
            blocks.setdefault(bid, {'funcId': None, 'section': s['name'], 'top': False})
            try:
                inputs = notebook.list_block_inputs(bid)
            except Exception:
                continue
            for i in inputs:
                if i['isReturnValue']:
                    continue
                try:
                    meta = notebook.get_block_input_meta(bid, i['name'])
                except Exception:
                    continue
                nested = meta.get('blockId')
                if nested and not (nested in blocks and blocks[nested]['section'] != s['name']):
                    stack.append(nested)
    return blocks, [s['name'] for s in sections], comments


buffers, queue, done = [], [([], '', 'notebook')], set()
while queue:
    path, func_id, name = queue.pop(0)
    _open(path)
    defined = notebook.list_custom_blocks()
    blocks, sections, comments = _buffer()
    buffers.append({'name': name, 'id': func_id, 'path': path, 'blocks': blocks,
                    'sections': sections, 'comments': comments,
                    'defines': [c['id'] for c in defined]})
    for c in defined:
        uuid = c['id'].split('<')[0]
        if uuid not in done:
            done.add(uuid)
            queue.append((path + [c['name']], c['id'], c['name']))
_close_all()
notebook.export_as_recipe(RECIPE)
json.dump({'buffers': buffers}, open(OUT, 'w'))
print('collected', len(buffers), 'buffers')
