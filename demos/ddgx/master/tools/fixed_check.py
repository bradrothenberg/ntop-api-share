"""Check of the fixed detail bodies: nTop reads every .implicit file of the model's FIXED list, meshes it and
writes an STL. The meshes show that nTop reads the files as solids of the expected size and position.

  python tools/fixed_check.py --model <module> <tolerance mm> [file stems ...]

Writes native/pilot/<stem>_fixed_meshes.json (triangles and bounds of every body, compared with the bounds
recorded in fixed/groups.json when the files were written). The STL files stay in .local/fixed_check/ .
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'model'))
sys.path.insert(0, str(ROOT / 'tools'))


def main(args):
    import numpy as np
    import fieldlab as fl
    import ntop_env
    from build_native import load_model
    name = args[args.index('--model') + 1]
    rest = [a for a in args if a not in ('--model', name)]
    tol = float(rest[0]) / 1000
    only = rest[1:]
    mod, built, parts = load_model(name, {})
    fixed = mod.FIXED
    scratch = ROOT / '.local' / 'fixed_check'
    scratch.mkdir(parents=True, exist_ok=True)
    seed = fl.export_recipe('seed', fl.sphere((0, 0, 0), 1.0), (-2, -2, -2), (2, 2, 2), scratch / 'seed.stl', 0.5, scratch, 'seed')
    doc = json.loads(seed.read_text())
    seed.unlink()
    length = next(v for v in doc['body'] if v.get('func', '').startswith('export_mesh'))['inputs'][1]
    while 'inputs' in length and not length['func'].startswith('mesh_from_implicit_body_2'):
        length = length['inputs'][0]
    tol_input = json.loads(json.dumps(length['inputs'][1]))
    body, files = [], []
    for n, (file, title, mat, show) in enumerate(fixed['bodies']):
        stem = Path(file).stem
        if only and stem not in only:
            continue
        stl = scratch / f'{stem}.stl'
        stl.unlink(missing_ok=True)
        files.append((stem, title, stl))
        body.append({'name': title, 'id': f'fc{n:04d}v', 'type': 'implicit', 'variable': True,
                     'contents': {'func': 'import_implicit<file_path>', 'type': 'implicit', 'id': f'fc{n:04d}i', 'name': 'import_implicit',
                                  'inputs': [{'type': 'file_path', 'value': {'val': str((ROOT / fixed['folder'] / file).resolve())}}]}})
        t = json.loads(json.dumps(tol_input))
        _set_length(t, tol)
        mesh = {'func': 'mesh_from_implicit_body_2<implicit,real>', 'type': 'mesh', 'id': f'fc{n:04d}m', 'name': 'mesh_from_implicit_body_2',
                'inputs': [{'ref': {'id': f'fc{n:04d}v'}, 'props': []}, t]}
        body.append({'name': title + ' mesh export', 'id': f'fc{n:04d}e', 'type': 'mesh_file_data',
                     'func': 'export_mesh<file_path,mesh,unit_length_enum>',
                     'inputs': [{'type': 'file_path', 'value': {'val': str(stl)}}, mesh, {'type': 'unit_length_enum', 'value': {'id': 'mm'}}]})
    doc['body'] = body
    recipe = scratch / f'{mod.STEM}_fixed.json'
    recipe.write_text(json.dumps(doc))
    notebook = recipe.with_suffix('.ntop')
    code, seconds = ntop_env.convert(recipe, notebook, f'fixed_{mod.STEM}.log', f'fixed bodies {mod.STEM}')
    print('ntopcl exit', code, 'seconds', seconds, flush=True)
    groups = {}
    g = ROOT / fixed['folder'] / 'groups.json'
    if g.exists():
        groups = json.loads(g.read_text())
    res = dict(model=name, tolerance_m=tol, ntopcl_exit=code, ntopcl_seconds=seconds, when=time.strftime('%Y-%m-%d %H:%M'), bodies={})
    for stem, title, stl in files:
        if not stl.exists():
            res['bodies'][stem] = dict(title=title, meshed=False)
            continue
        if stl.stat().st_size <= 84:
            res['bodies'][stem] = dict(title=title, meshed=False, tolerance_m=tol, note='empty mesh at this tolerance')
            print(stem, 'empty mesh', flush=True)
            continue
        v, f = fl.read_stl(stl)
        row = dict(title=title, meshed=True, tolerance_m=tol, triangles=int(len(f)), mesh_min=v.min(0).round(4).tolist(), mesh_max=v.max(0).round(4).tolist())
        if stem in groups:
            lo, hi = np.array(groups[stem]['lo']), np.array(groups[stem]['hi'])
            row['inside_recorded_box'] = bool((v.min(0) >= lo - 2 * tol).all() and (v.max(0) <= hi + 2 * tol).all())
        res['bodies'][stem] = row
        print(stem, row, flush=True)
    out = ROOT / 'native' / 'pilot'
    out.mkdir(parents=True, exist_ok=True)
    record = out / f'{mod.STEM}_fixed_meshes.json'
    if only and record.exists():                                      # a rerun of some bodies keeps the rows of the others
        old = json.loads(record.read_text())
        old['bodies'].update(res['bodies'])
        res['bodies'] = old['bodies']
    record.write_text(json.dumps(res, indent=1))
    notebook.unlink(missing_ok=True)


def _set_length(node, metres):
    """Set the value of a length input written by fieldlab (whatever unit form it uses)."""
    v = node.get('value')
    if isinstance(v, dict) and 'val' in v:
        v['val'] = metres * (v['val'] / 0.5) if v['val'] else metres
        return True
    for c in node.get('inputs', []):
        if _set_length(c, metres):
            return True
    return False


if __name__ == '__main__':
    main(sys.argv[1:])
