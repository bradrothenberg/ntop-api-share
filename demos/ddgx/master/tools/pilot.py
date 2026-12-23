"""Pilot: nTop meshes one body from its own recipe, then the Python field is evaluated at the vertices of
nTop's mesh. Small values mean nTop and Python compute the same shape.

  python tools/pilot.py --model <module> <tag> "<body name>" <tolerance mm> [box x0 y0 z0 x1 y1 z1] [key=value ...]

Examples
  python tools/pilot.py --model stack tiles "Heat shield tiles" 3 box 4.3 -0.6 100 4.7 0.6 101.2
  python tools/pilot.py --model stack flap "Aft left flap" 20 flap_al=40

box meshes only that part of the body (keep it small for fine detail: the triangle count grows with
area / tolerance^2). key=value sets an input of the model's design table.
Writes native/pilot/<stem>_<tag>_verify.json. The recipe, nTop's notebook and its STL are scratch files in
.local/pilot/ ; the notebook holds the whole mesh and is deleted after the comparison (--keep keeps it).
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
    import torch
    import fieldlab as fl
    import ntop_env
    from build_native import load_model
    assert '--model' in args, __doc__
    i = args.index('--model')
    name = args[i + 1]
    args = args[:i] + args[i + 2:]
    keep = '--keep' in args
    args = [a for a in args if a != '--keep']
    tag, body, tol = args[0], args[1], float(args[2]) / 1000
    over = {k: float(v) for k, v in (a.split('=') for a in args[3:] if '=' in a)}
    mod, built, parts = load_model(name, over)
    part = next((p for p in parts if p.name == body), None)
    assert part is not None, f'no body {body!r}; bodies: {[p.name for p in parts]}'
    lo, hi = part.lo, part.hi
    if 'box' in args:
        i = args.index('box')
        lo, hi = [float(v) for v in args[i + 1:i + 4]], [float(v) for v in args[i + 4:i + 7]]
    field = part.field
    scratch = ROOT / '.local' / 'pilot'
    scratch.mkdir(parents=True, exist_ok=True)
    out = ROOT / 'native' / 'pilot'
    out.mkdir(parents=True, exist_ok=True)
    stem = f'{mod.STEM}_{tag}'
    stl = scratch / f'{stem}.stl'
    stl.unlink(missing_ok=True)
    recipe = fl.export_recipe('Pilot ' + body, field, lo, hi, stl, tol, scratch, stem)
    print('recipe variables', len(json.loads(recipe.read_text())['body']), 'graph nodes', fl.node_count([field]), flush=True)
    notebook = recipe.with_suffix('.ntop')
    code, seconds = ntop_env.convert(recipe, notebook, f'pilot_{stem}.log', f'pilot {stem}')
    print('ntopcl exit', code, 'seconds', seconds, 'stl', stl.exists(), flush=True)
    if not stl.exists():
        print((ntop_env.LOGS / f'pilot_{stem}.log').read_text(errors='replace')[-1500:])
        sys.exit(1)
    v, f = fl.read_stl(stl)
    vals = []
    with torch.no_grad():
        for k in range(0, len(v), 2_000_000):
            q = torch.tensor(v[k:k + 2_000_000], dtype=torch.float64, device=fl.DEV)
            vals.append(np.abs(fl.evaluate(field, q[:, 0], q[:, 1], q[:, 2]).cpu().numpy().ravel()))
    val = np.concatenate(vals)
    res = dict(model=name, body=body, inputs=over, box=[list(lo), list(hi)], triangles=int(len(f)), vertices=int(len(v)), tolerance_m=tol,
               python_field_at_ntop_vertices=dict(mean_abs_m=float(val.mean()), p99_abs_m=float(np.quantile(val, 0.99)), max_abs_m=float(val.max())),
               mesh_bounds_min=v.min(0).round(4).tolist(), mesh_bounds_max=v.max(0).round(4).tolist(),
               ntopcl_exit=code, ntopcl_seconds=seconds, stl_bytes=stl.stat().st_size, when=time.strftime('%Y-%m-%d %H:%M'))
    print(json.dumps(res), flush=True)
    (out / f'{stem}_verify.json').write_text(json.dumps(res, indent=1))
    if not keep:
        notebook.unlink(missing_ok=True)          # it stores the whole mesh: hundreds of MB for a fine one


if __name__ == '__main__':
    main(sys.argv[1:])
