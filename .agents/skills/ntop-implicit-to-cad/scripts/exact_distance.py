"""Exact distances from points to the faces of a STEP file (point to trimmed surface, not to a tessellation).

  python exact_distance.py <file.step> <points> [--output out.json] [--save-distances d.npy] [--sample N] [--seed S]
                           [--workers W] [--scale F] [--thresholds 0.05,0.5,1,2] [--zones zones.npy]
                           [--require-share MM:PERCENT] [--require-worst MM]

<points>: .npy [n, 3], .csv or .txt with three columns, or .stl (binary or ASCII; its vertices are used, each once).
--scale multiplies the point coordinates (nTop writes STEP and some meshes in metres: use --scale 1000).
--zones: integer array [n], one zone id per point (same order as the points file); statistics are then also given per
zone. Report junction zones separately: a whole-body average hides a blend that is 2 mm off.

Typical use: the points are the vertices of the mesh nTop made of the implicit body ("model to CAD"). The other
direction ("CAD to model") is measured by evaluating the model field at points sampled inside the CAD faces. Both
directions are needed: each one is blind to a face that is missing in the other.

Exit code 0, or 2 if a --require condition fails."""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import occ_kit as occ  # noqa: E402


def stl_vertices(path):
    raw = Path(path).read_bytes()
    n = struct.unpack('<I', raw[80:84])[0] if len(raw) >= 84 else -1
    if n >= 0 and len(raw) == 84 + 50 * n:                                      # binary
        rec = np.frombuffer(raw, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
        V = rec['v'].reshape(-1, 3).astype(float)
    else:                                                                       # ASCII
        V = np.array([[float(x) for x in ln.split()[1:4]] for ln in raw.decode('ascii', 'ignore').splitlines() if ln.strip().startswith('vertex')])
    return np.unique(V, axis=0)


def load_points(path):
    p = Path(path)
    if p.suffix.lower() == '.npy':
        return np.load(p).reshape(-1, 3).astype(float)
    if p.suffix.lower() == '.stl':
        return stl_vertices(p)
    return np.loadtxt(p, delimiter=',' if p.suffix.lower() == '.csv' else None, ndmin=2)[:, :3].astype(float)


def stats(d, thresholds):
    d = d[np.isfinite(d)]
    if len(d) == 0:
        return dict(points=0)
    out = dict(points=int(len(d)), mean_mm=float(d.mean()), p99_mm=float(np.percentile(d, 99)), worst_mm=float(d.max()))
    for t in thresholds:
        out['within_%g_mm_percent' % t] = float(100.0 * (d <= t).mean())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('step'); ap.add_argument('points')
    ap.add_argument('--output'); ap.add_argument('--save-distances')
    ap.add_argument('--sample', type=int, help='measure a random sample of this many points')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--thresholds', default='0.05,0.5,1,2')
    ap.add_argument('--zones')
    ap.add_argument('--require-share', help='MM:PERCENT, for example 0.05:99.5')
    ap.add_argument('--require-worst', type=float)
    ap.add_argument('--default-reader', action='store_true', help='read the STEP with the repairing reader (default: repair off)')
    a = ap.parse_args()

    P = load_points(a.points) * a.scale
    zones = np.load(a.zones) if a.zones else None
    if zones is not None and len(zones) != len(P):
        raise SystemExit('zones has %d entries for %d points (an STL is reduced to unique vertices: give points as .npy with zones)' % (len(zones), len(P)))
    idx = np.arange(len(P))
    if a.sample and a.sample < len(P):
        idx = np.sort(np.random.default_rng(a.seed).choice(len(P), a.sample, replace=False))
    shape = occ.read_step(a.step, fix=a.default_reader)
    d = occ.distances(shape, P[idx], a.workers)
    th = [float(x) for x in a.thresholds.split(',')]
    out = dict(step=str(a.step), points_file=str(a.points), points_total=int(len(P)), measured=int(len(idx)), not_computed=int(np.isnan(d).sum()),
               faces=len(occ.faces_of(shape)), all=stats(d, th))
    w = int(np.nanargmax(d)); out['worst_point'] = [float(x) for x in P[idx][w]]
    if zones is not None:
        out['zones'] = {str(int(z)): stats(d[zones[idx] == z], th) for z in np.unique(zones[idx])}
    ok = True
    if a.require_share:
        mm, pc = (float(x) for x in a.require_share.split(':'))
        share = 100.0 * (d[np.isfinite(d)] <= mm).mean()
        out['require_share'] = dict(mm=mm, percent=pc, measured_percent=float(share), passed=bool(share >= pc)); ok &= share >= pc
    if a.require_worst is not None:
        out['require_worst'] = dict(mm=a.require_worst, measured_mm=out['all']['worst_mm'], passed=bool(out['all']['worst_mm'] <= a.require_worst))
        ok &= out['all']['worst_mm'] <= a.require_worst
    out['passed'] = bool(ok)
    if a.save_distances:
        full = np.full(len(P), np.nan); full[idx] = d; np.save(a.save_distances, full)
    txt = json.dumps(out, indent=1)
    if a.output:
        Path(a.output).write_text(txt, encoding='utf-8')
    print(txt)
    return 0 if ok else 2


if __name__ == '__main__':
    raise SystemExit(main())
