"""Picture of a model's bodies from the Python field (marching cubes + pyvista). For checking shapes quickly;
it is not nTop's own rendering.

  python tools/look.py --model <module> <tag> [options] [key=value ...]

Options
  --only "Body A" "Body B" ...   bodies to draw (default: the bodies shown when the notebook opens)
  --box x0 y0 z0 x1 y1 z1        draw only what lies in this box
  --h <cell size m>              cell size for every body (default: each body's own h, limited by --cells)
  --cells <millions>             upper limit of grid cells per body (default 40); the cell size grows to respect it
  --detail <cell size m> "Body" ...   these bodies get this cell size whatever --cells says; they are meshed block
                                 by block (for thin, finely patterned bodies such as tiles; joints need about half
                                 their width as cell size). Another number starts another group:
                                 --detail 0.004 "Tiles" 0.008 "Engines"
  --out <file.png>               write the picture here (relative to the project folder) instead
  --eye x y z  --target x y z    camera (default: the model's VIEW)
  --half <m>                     parallel view: metres from the picture centre to its top (default: the model's VIEW)
  --fov <deg>                    perspective view with this angle instead
  --size w h                     picture size (default 1600 1100)
key=value sets an input of the model's design table. Writes preview/notebook/<stem>/<tag>.png and prints the
cell size used for each body: detail smaller than about two cells is not in the picture.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'model'))
sys.path.insert(0, str(ROOT / 'tools'))
FLAGS = {'--detail': None, '--out': 1, '--only': None, '--box': 6, '--h': 1, '--cells': 1, '--eye': 3, '--target': 3, '--fov': 1, '--half': 1, '--size': 2, '--model': 1}


def parse(args):
    opt, rest, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a in FLAGS:
            n = FLAGS[a]
            if n is None:
                j = i + 1
                while j < len(args) and not args[j].startswith('--') and '=' not in args[j]:
                    j += 1
                opt[a], i = args[i + 1:j], j
            else:
                opt[a], i = args[i + 1:i + 1 + n], i + 1 + n
        else:
            rest.append(a)
            i += 1
    return opt, rest


def in_blocks(field, lo, hi, h, cells=260):
    """Mesh a box at cell size h in blocks of cells^3, so a fine cell size on a large thin body fits in memory."""
    import numpy as np
    import fieldlab as fl
    step = cells * h
    count = np.maximum(np.ceil((hi - lo) / step - 1e-9).astype(int), 1)
    vs, fs, ns, base = [], [], [], 0
    for i in range(count[0]):
        for j in range(count[1]):
            for k in range(count[2]):
                a = lo + step * np.array([i, j, k])
                b = np.minimum(a + step, hi)
                v, f, n = fl.mesh_field(field, a, b, h, refine=1, relax=0)
                if len(f):
                    vs.append(v), fs.append(f + base), ns.append(n)
                    base += len(v)
    if not vs:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), np.zeros((0, 3), np.float32)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(ns)


def meshes(mod, parts, opt):
    """[(part, vertices, faces, normals, cell size)] for the chosen bodies."""
    import numpy as np
    import fieldlab as fl
    only = opt.get('--only')
    chosen = [p for p in parts if (p.name in only if only else p.show)]
    box = [float(v) for v in opt['--box']] if '--box' in opt else None
    limit = float(opt.get('--cells', [40])[0]) * 1e6
    detail, size = {}, None
    for word in opt.get('--detail', []):
        try:
            size = float(word)
        except ValueError:
            detail[word] = size
    out = []
    for p in chosen:
        lo, hi = np.array(p.lo), np.array(p.hi)
        if box:
            lo, hi = np.maximum(lo, box[:3]), np.minimum(hi, box[3:])
            if np.any(hi <= lo):
                continue
        h = float(opt['--h'][0]) if '--h' in opt else (p.h or float(np.linalg.norm(hi - lo)) / 400)
        h = max(h, float(np.prod(hi - lo) / limit) ** (1 / 3))
        t = time.time()
        if p.name in detail:
            h = detail[p.name]
            v, f, n = in_blocks(p.field, lo, hi, h)
        else:
            v, f, n = fl.mesh_field(p.field, lo, hi, h, refine=1, relax=0)
        print(f'{p.name}: cell {h * 1000:.1f} mm, {len(f)} triangles, {time.time() - t:.0f} s', flush=True)
        if len(f):
            out.append((p, v, f, n, h))
    return out


def picture(mod, items, file, opt):
    import numpy as np
    import pyvista as pv
    pv.OFF_SCREEN = True
    size = [int(v) for v in opt.get('--size', [1600, 1100])]
    pl = pv.Plotter(off_screen=True, window_size=size, lighting='none')
    pl.set_background((0.93, 0.94, 0.96), top=(0.70, 0.76, 0.84))
    eye = [float(v) for v in opt.get('--eye', mod.VIEW['eye'])]
    target = [float(v) for v in opt.get('--target', mod.VIEW['target'])]
    d = np.array(eye) - np.array(target)
    span = float(np.linalg.norm(d))
    side = np.cross(d / span, [0, 0, 1.0])
    for pos, power in ((np.array(eye) + span * (0.6 * side + [0, 0, 0.7]), 1.0), (np.array(eye) - span * (1.2 * side) + [0, 0, 0.2 * span], 0.45),
                       (np.array(target) - d * 0.3 + [0, 0, -span], 0.35)):
        pl.add_light(pv.Light(position=tuple(pos), focal_point=tuple(target), intensity=power, light_type='scene light'))
    for p, v, f, n, _ in items:
        faces = np.hstack([np.full((len(f), 1), 3, np.int64), f.astype(np.int64)]).ravel()
        mesh = pv.PolyData(v.astype(np.float32), faces)
        mesh.point_data['Normals'] = n
        mesh.point_data.active_normals_name = 'Normals'
        pl.add_mesh(mesh, color=mod.COLORS[p.mat], smooth_shading=True, split_sharp_edges=False, specular=0.25, specular_power=20, ambient=0.18, diffuse=0.85)
    pl.camera.position, pl.camera.focal_point, pl.camera.up = eye, target, (0, 0, 1)
    if '--fov' in opt:
        pl.camera.view_angle = float(opt['--fov'][0])
    else:                                         # as the notebook opens: parallel view, half_height metres from centre to top
        pl.camera.parallel_projection = True
        pl.camera.parallel_scale = float(opt.get('--half', [mod.VIEW['half_height']])[0])
    pl.camera.clipping_range = (span * 0.01, span * 20)
    file.parent.mkdir(parents=True, exist_ok=True)
    pl.screenshot(str(file))
    pl.close()
    print('wrote', file, flush=True)


def main(args):
    from build_native import load_model
    opt, rest = parse(args)
    assert '--model' in opt and rest, __doc__
    over = {k: float(v) for k, v in (a.split('=') for a in rest if '=' in a)}
    tag = next(a for a in rest if '=' not in a)
    mod, built, parts = load_model(opt['--model'][0], over)
    items = meshes(mod, parts, opt)
    file = ROOT / opt['--out'][0] if '--out' in opt else ROOT / 'preview' / 'notebook' / mod.STEM / f'{tag}.png'
    picture(mod, items, file, opt)


if __name__ == '__main__':
    main(sys.argv[1:])
