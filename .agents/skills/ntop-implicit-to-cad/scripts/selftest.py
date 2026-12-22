"""Self-test of the kit and a miniature of the whole route, on a body small enough to run in under a minute.

  python selftest.py [--out <dir>] [--workers 4]

The "model": a block 80 x 60 mm whose top is a free-form surface z = h(x, y), given as an implicit field (negative
inside), with a second, slanted cutting plane. The test goes through the same steps as a real conversion:

  1. surface written from the model's own equation (interpolated on an oversized domain, error measured)
  2. clip faces as exact planes
  3. faces split against each other, pieces selected by the model field, sewn (no kernel boolean)
  4. unify, tighten, bounded pcurves
  5. STEP AP242 with names, layers, colours and the measured tolerance in the header
  6. read back with repair off; audit; exact distances both ways
  7. two planted defects that the checks must catch (a missing face; a top face 0.2 mm too high)

Prints PASS or FAIL per step; exit code 0 only if all pass. Run it once in a new environment before trusting the kit."""
import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import occ_kit as occ  # noqa: E402

A, B = 40.0, 30.0                                          # half sizes of the block
N = np.array([0.6, 0.0, 0.8]); D = 38.0                    # slanted cut: N.x <= D (takes off one upper edge)


def h(x, y):
    return 20.0 + 3.0 * np.sin(x / 20.0) * np.cos(y / 15.0)


def field(P):
    """The model: max of half-spaces and the free-form top. Negative inside, zero on the surface."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    return np.max([z - h(x, y), -z, np.abs(x) - A, np.abs(y) - B, P @ N - D], axis=0)


def build(top_shift=0.0, drop=None):
    lo, hi = np.array([-A, -B, 0.0]), np.array([A, B, 25.0])
    u = np.linspace(-A - 10, A + 10, 51); v = np.linspace(-B - 10, B + 10, 41)        # overbuilt: trimmed by the clips
    X, Y = np.meshgrid(u, v, indexing='ij')
    pts = np.dstack([X, Y, h(X, Y) + top_shift])
    surf, tu, tv, poles = occ.interp_surface(pts, u, v)
    um, vm = (u[:-1] + u[1:]) / 2, (v[:-1] + v[1:]) / 2                                # error between the grid points
    Q = occ.eval_surface(poles, tu, tv, um, vm)
    fit = float(np.abs(Q[..., 2] - h(Q[..., 0], Q[..., 1]) - top_shift).max())
    named = [('TOP', occ.face(surf)),
             ('BOTTOM', occ.plane_face([0, 0, 0], [0, 0, -1], lo, hi)),
             ('SIDE.x+', occ.plane_face([A, 0, 0], [1, 0, 0], lo, hi)), ('SIDE.x-', occ.plane_face([-A, 0, 0], [-1, 0, 0], lo, hi)),
             ('SIDE.y+', occ.plane_face([0, B, 0], [0, 1, 0], lo, hi)), ('SIDE.y-', occ.plane_face([0, -B, 0], [0, -1, 0], lo, hi)),
             ('CUT', occ.plane_face(N * D, N, lo, hi))]
    if drop:
        named = [x for x in named if x[0] != drop]
    pieces = occ.split(named)
    kept, rows = occ.select(pieces, field, tol=0.003, source_tol=[fit] + [0.0] * (len(named) - 1))
    shape, tol, free, many = occ.close([f for _, f, _ in kept])
    return dict(fit=fit, kept=kept, rows=rows, shape=shape, sew_tol=tol, free=free, many=many, pieces=len(pieces))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out'); ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    out = Path(a.out) if a.out else Path(tempfile.mkdtemp(prefix='i2c_selftest_'))
    out.mkdir(parents=True, exist_ok=True)
    results = []

    def step(name, ok, detail):
        results.append(bool(ok)); print('%s  %s: %s' % ('PASS' if ok else 'FAIL', name, detail), flush=True)

    b = build()
    step('1 surface from the equation', b['fit'] < 1e-3, 'largest error between grid points %.2e mm' % b['fit'])
    step('3 split and select', len(b['kept']) == 7 and b['free'] == 0 and b['many'] == 0,
         '%d pieces, %d kept, sewn at %g mm, %d free edges' % (b['pieces'], len(b['kept']), b['sew_tol'], b['free']))
    if b['free']:
        print('cannot go on without a closed shell'); return 1
    so = occ.for_exchange(occ.solid(b['shape']))
    d0 = occ.describe(so)
    # exact volume of the model: integral of min(h, slanted plane) over the block footprint, by quadrature
    xs = np.linspace(-A, A, 1601); ys = np.linspace(-B, B, 1201)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = np.clip(np.minimum(h(X, Y), (D - N[0] * X) / N[2]), 0, None)
    vol = float(np.trapezoid(np.trapezoid(Z, ys, axis=1), xs)) if hasattr(np, 'trapezoid') else float(np.trapz(np.trapz(Z, ys, axis=1), xs))
    step('4 solid', d0['valid'] and d0['solids'] == 1 and abs(d0['volume_mesh_mm3'] - vol) < 5e-3 * vol,
         'valid %s, %d faces, largest tolerance %.2e mm, volume %.1f (model %.1f) mm3' % (d0['valid'], d0['faces'], d0['max_tolerance_mm'], d0['volume_mesh_mm3'], vol))

    # names follow the faces through unify/tighten: relabel from the model, as a real build does
    faces = occ.faces_of(so)
    leaves = dict(TOP=lambda P: P[:, 2] - h(P[:, 0], P[:, 1]), BOTTOM=lambda P: -P[:, 2], CUT=lambda P: P @ N - D)
    leaves.update({'SIDE.x+': lambda P: P[:, 0] - A, 'SIDE.x-': lambda P: -P[:, 0] - A, 'SIDE.y+': lambda P: P[:, 1] - B, 'SIDE.y-': lambda P: -P[:, 1] - B})
    layer_of = lambda n: 'FREEFORM' if n == 'TOP' else 'PLANES'
    colour = {'FREEFORM': (0.85, 0.35, 0.25), 'PLANES': (0.35, 0.55, 0.80)}
    tagged = []
    for f in faces:
        p = occ.points_in_face(f, 5)
        name = min(leaves, key=lambda k: float(np.abs(leaves[k](p)).max()))
        tagged.append((f, name, layer_of(name), colour[layer_of(name)]))
    path = out / 'selftest_solid.step'
    unc = occ.declared_uncertainty(d0['max_tolerance_mm'])
    ok, status = occ.write_step(path, 'SELFTEST', [dict(name='SELFTEST', layer='BODY', colour=(0.7, 0.7, 0.7), shape=so, faces=tagged)], unc)
    t = occ.scan(path)
    step('5 STEP written', ok and any('AP242' in s for s in t['schema']) and t['named_faces'] == t['advanced_faces'] == 7 and len(t['layers']) == 3,
         'schema %s, %d of %d faces named, layers %s, header %s mm' % (t['schema'], t['named_faces'], t['advanced_faces'], t['layers'], t['uncertainty']))

    strict = occ.describe(occ.read_step(path, fix=False)); loose = occ.describe(occ.read_step(path, fix=True))
    step('6a read back, repair off', strict['valid'] and strict['solids'] == 1 and strict['faces'] == 7 and strict['free_edges'] == 0
         and strict['faces'] == loose['faces'] and strict['max_tolerance_mm'] <= unc * (1 + 1e-6),
         'valid %s, %d solid, %d faces, largest tolerance %.2e mm (default reader: valid %s, %d faces)' %
         (strict['valid'], strict['solids'], strict['faces'], strict['max_tolerance_mm'], loose['valid'], loose['faces']))

    rng = np.random.default_rng(0)
    xy = (rng.random((600, 2)) * 2 - 1) * [A - 1, B - 1]
    P = np.c_[xy, h(xy[:, 0], xy[:, 1])]
    P = P[P @ N < D - 2.0][:400]                                                # model surface points on the top, clear of the cut
    back = occ.read_step(path, fix=False)
    d = occ.distances(back, P, a.workers)
    hx = 3.0 / 20.0 * np.cos(P[:, 0] / 20.0) * np.cos(P[:, 1] / 15.0); hy = -3.0 / 15.0 * np.sin(P[:, 0] / 20.0) * np.sin(P[:, 1] / 15.0)
    n = np.c_[-hx, -hy, np.ones(len(P))]; n /= np.linalg.norm(n, axis=1)[:, None]
    d2 = occ.distances(back, P + 0.25 * n, a.workers)
    step('6b model to CAD, exact', d.max() < 1e-3 and np.abs(d2 - 0.25).max() < 1e-3,
         '%d model points: worst %.2e mm; the same pushed off by 0.25 mm read %.4f to %.4f mm' % (len(P), d.max(), d2.min(), d2.max()))
    S, _t, _f = occ.tessellate(occ.copy(back), 0.5, 0.3)                         # mesh vertices lie on the faces: a dense CAD sample
    w = float(np.abs(field(S)).max())
    step('6c CAD to model', w < 1e-3, '%d points on the CAD faces: worst field value %.2e mm' % (len(S), w))

    # planted: one clip forgotten. The build still closes and is "valid": split-and-select cannot see a face nobody
    # offered. The expected-names count and the CAD-to-model sample must both catch it.
    bad = build(drop='CUT')
    names = sorted(set(n for n, _, _ in bad['kept']))
    Sb, _t, _f = occ.tessellate(occ.copy(bad['shape']), 0.5, 0.3)
    wb = float(np.abs(field(Sb)).max())
    step('7a planted: missing face', bad['free'] == 0 and 'CUT' not in names and wb > 1.0,
         'without the cut the shell still closes (%d free edges); caught by the expected names (%d of 7) and by CAD to model (worst %.2f mm)' % (bad['free'], len(names), wb))
    hi_ = build(top_shift=0.2)                                                  # planted: top 0.2 mm too high
    top_rows = [r for r in hi_['rows'] if r['name'] == 'TOP']
    step('7b planted: wrong face', not any(r['kept'] for r in top_rows) and hi_['free'] > 0,
         'top shifted 0.2 mm: its nearest piece reads %.3f mm on the field, all are dropped; %d free edges' % (min(abs(r['field_median_mm']) for r in top_rows if 'field_median_mm' in r), hi_['free']))

    print('files in', out)
    print('SELFTEST PASSED' if all(results) else 'SELFTEST FAILED')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
