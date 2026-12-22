"""Custom block analysis report for a .ntop file, through the Notebook API.

    python analyze.py <notebook.ntop> [-o output.md] [--author NAME]

Opens the notebook in the running nTop (discarding unsaved work there), runs
collect.py in the live console over SSH, and fills template.md.

Everything comes from the live API except one thing: the function id of a block
nested in another block's input, which the API doesn't expose. For those, the
notebook's exported recipe is used as a lookup from block name to function id,
and for nothing else.
"""
import argparse
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from jinja2 import Environment

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ssh_console import HOST, PORT, ConsoleError, connect, send  # noqa: E402

UUID = re.compile(r'user_func_([0-9a-f_]+)')
SKIP = ('core.var', 'core.list<')  # variables and list containers, not blocks


def uuid_of(func_id):
    m = UUID.match(func_id or '')
    return m.group(1) if m else None


def _send(line, timeout=10.0):
    reply = send(line, timeout=timeout)
    if 'Traceback' in (reply or ''):
        sys.exit(f'Console error on: {line}\n{reply}')
    return reply


def collect(ntop_path):
    try:
        connect()
    except ConsoleError as e:
        sys.exit(f'nTop console not reachable over SSH on {HOST}:{PORT}. Start an nTop build with '
                 'the SSH console, open any notebook and its Python Console panel, and retry.\n'
                 f'{e}')
    tmp = Path(tempfile.gettempdir())
    out, recipe = tmp / 'ntop_cb_collected.json', tmp / 'ntop_cb_recipe.json'
    out.unlink(missing_ok=True)
    recipe.unlink(missing_ok=True)
    # One short line per send: long single-line sends have been seen to arrive truncated.
    _send(f"p=r'{Path(ntop_path).resolve().as_posix()}'")
    _send("notebook.open_notebook(p)", timeout=300)
    _send(f"OUT=r'{out.as_posix()}'")
    _send(f"RECIPE=r'{recipe.as_posix()}'")
    _send(f"p=r'{(HERE / 'collect.py').as_posix()}'")
    _send("exec(open(p).read())", timeout=600)
    if not out.exists() or not recipe.exists():
        sys.exit('collect.py finished without writing its output; check the console.')
    return json.loads(out.read_text()), json.loads(recipe.read_text())


def _recipe_names(obj, names):
    """Block name -> set of function ids, for every call anywhere under obj."""
    if isinstance(obj, dict):
        if 'func' in obj and 'name' in obj:
            names[obj['name']].add(obj['func'])
        for v in obj.values():
            _recipe_names(v, names)
    elif isinstance(obj, list):
        for v in obj:
            _recipe_names(v, names)


def resolve(buffers, recipe):
    """Function id of every block in every buffer. Top-level ids come from the API;
    nested ones are looked up by name in that buffer's recipe body."""
    recipes = {'': recipe}
    recipes.update({i['name']: i for i in recipe['imports']})
    unresolved = []
    for b in buffers:
        rec = recipes[b['id'].split('<')[0]]
        body, inputs = defaultdict(set), defaultdict(set)
        _recipe_names(rec['body'], body)
        _recipe_names(rec.get('inputs', []), inputs)
        input_names = {i['name'] for i in rec.get('inputs', [])}
        calls, nested = [], []
        for bid, info in b['blocks'].items():
            func = info['funcId']
            if func is None:
                if bid in input_names or (bid in inputs and bid not in body):
                    continue  # a custom block's input parameter or its default value
                if len(body.get(bid, ())) != 1:
                    unresolved.append(f"{b['name']}: {bid}")
                    continue
                func = next(iter(body[bid]))
            if not func.startswith(SKIP):
                calls.append((func, info['section']))
                if not info['top']:
                    nested.append(info['section'])
        b['calls'] = calls
        b['funcs'] = [f for f, _ in calls]
        b['nested_sections'] = nested
    return unresolved


def native_name(func_id):
    return func_id.split('<')[0].split('.')[-1].replace('_', ' ').title()


def analyze(buffers, notebook_name):
    main, cbs = buffers[0], buffers[1:]
    names = {uuid_of(b['id']): b['name'] for b in cbs}
    children = {uuid_of(b['id']): Counter(filter(None, map(uuid_of, b['funcs']))) for b in cbs}
    main_counts = Counter(filter(None, map(uuid_of, main['funcs'])))

    def subtree(u, prefix, lines, path):
        kids = sorted(children.get(u, ()), key=names.get)
        for i, k in enumerate(kids):
            last = i == len(kids) - 1
            lines.append(f"{prefix}{'└── ' if last else '├── '}{names[k]}")
            if k not in path:
                subtree(k, prefix + ('    ' if last else '│   '), lines, path | {k})

    lines = [f'{notebook_name} (main workflow)', '│']
    top = sorted(main_counts, key=names.get)
    for i, u in enumerate(top):
        last = i == len(top) - 1
        lines.append(f"{'└── ' if last else '├── '}[×{main_counts[u]}]".ljust(10) + names[u])
        subtree(u, ' ' * 10 if last else '│' + ' ' * 9, lines, {u})

    natives = Counter(native_name(f) for f in main['funcs'] if not uuid_of(f))
    top_level = [v for v in main['blocks'].values() if v['top']]
    sections = [{
        'name': s,
        'top_level': sum(v['section'] == s for v in top_level),
        'total': sum(v['section'] == s for v in top_level)
                 + sum(sec == s for sec in main['nested_sections']),
    } for s in main['sections']]
    summary = [
        ('Sections', len(main['sections'])),
        ('Top-level blocks', len(top_level)),
        ('Variables', sum(v['funcId'].startswith('core.var') for v in top_level)),
        ('Total blocks', sum(s['total'] for s in sections)),
        ('Native block instances', sum(natives.values())),
        ('Distinct native blocks', len(natives)),
        ('Custom blocks', f'{len(cbs)} defined, {len(main_counts)} used, '
                          f'{sum(main_counts.values())} instances'),
        ('Floating comments', sum(main['comments'].values())),
    ]
    name_counts = Counter(b['name'] for b in cbs)
    return {
        # open_custom_block() takes a display name, so for a shared name it can't pick a
        # definition: those definitions' contents may be read from the wrong one.
        'duplicate_names': sorted((n, c) for n, c in name_counts.items() if c > 1),
        'summary': summary,
        'sections': sections,
        'main_cbs': [{'display_name': names[u], 'id': u, 'instances': main_counts[u]}
                     for u in sorted(main_counts, key=names.get)],
        'defined_cb_count': len(cbs),
        'tree': '\n'.join(lines),
        'native_blocks': [{'name': n, 'instances': c}
                          for n, c in sorted(natives.items(), key=lambda t: (-t[1], t[0]))],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('ntop', type=Path)
    ap.add_argument('-o', '--output', type=Path)
    ap.add_argument('--author', default='')
    args = ap.parse_args()
    ntop = args.ntop
    if not ntop.is_file():
        sys.exit(f'No such file: {ntop}')
    data, recipe = collect(ntop)
    unresolved = resolve(data['buffers'], recipe)
    ctx = analyze(data['buffers'], ntop.stem)
    ctx.update(notebook_name=ntop.stem, date=date.today().isoformat(), source_file=ntop.name,
               method='Walk every block in the notebook and in each custom block through the '
                      'Notebook API (`list_blocks`, `get_block_input_meta`, `open_custom_block`). '
                      'Function ids of nested blocks, which the API does not expose, are looked '
                      'up by block name in the exported recipe.',
               author=args.author, unresolved=unresolved,
               # Not readable through the API; taken from the recipe.
               title=recipe.get('displayname', ''),
               description=recipe.get('description', '').removeprefix('$markdown-enabled$').strip())
    env = Environment(trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)
    text = env.from_string((HERE / 'template.md').read_text(encoding='utf-8')).render(**ctx)
    out = args.output or ntop.with_name(f'{ntop.stem}_report.md')
    out.write_text(text, encoding='utf-8')
    print('wrote', out, f'({len(unresolved)} unresolved)' if unresolved else '')


if __name__ == '__main__':
    main()
