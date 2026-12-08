"""Audit a STEP file as written: what the text declares, and what a kernel gets from it with repair off and on.

  python step_audit.py <file.step> [--output audit.json] [--expected-solids N] [--expected-faces N]
                       [--require-closed] [--max-tolerance MM] [--min-face-area MM2] [--allow-small-faces N]

Reads the file twice: with every repair mode of the reader off (what the file really says) and with the default
reader (what most viewers show). A deliverable passes only if both readings agree and the strict one is valid. A file
that is valid only after repair was seen to arrive in a second CAD kernel as hundreds of one-face bodies.

Exit code 0 = every check asked for passed, 2 = at least one failed, 3 = the strict read was not possible.
The audit says nothing about whether the shape is the right shape: measure that with exact_distance.py."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import occ_kit as occ  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('step')
    ap.add_argument('--output')
    ap.add_argument('--expected-solids', type=int)
    ap.add_argument('--expected-faces', type=int)
    ap.add_argument('--require-closed', action='store_true', help='no free edge and no edge on more than two faces')
    ap.add_argument('--max-tolerance', type=float, help='largest edge or vertex tolerance allowed, mm')
    ap.add_argument('--min-face-area', type=float, default=1.0, help='faces under this area (mm2) are counted as small')
    ap.add_argument('--allow-small-faces', type=int, help='largest number of small faces allowed')
    a = ap.parse_args()

    out = dict(file=str(a.step), text=occ.scan(a.step))
    code = 0
    try:
        strict = occ.read_step(a.step, fix=False)
        out['strict_read'] = occ.describe(strict, a.min_face_area)
    except RuntimeError as e:
        strict = None; out['strict_read'] = dict(error=str(e)); code = 3
    loose = occ.read_step(a.step, fix=True)
    out['default_read'] = occ.describe(loose, a.min_face_area)

    checks = []

    def check(name, ok, detail):
        checks.append(dict(check=name, passed=bool(ok), detail=detail))

    s, d = out.get('strict_read', {}), out['default_read']
    if strict is not None:
        check('valid with repair off', s['valid'], 'valid=%s' % s['valid'])
        check('repair changes nothing', (s['solids'], s['faces'], s['free_edges']) == (d['solids'], d['faces'], d['free_edges']),
              'strict solids/faces/free edges %d/%d/%d, default %d/%d/%d' % (s['solids'], s['faces'], s['free_edges'], d['solids'], d['faces'], d['free_edges']))
        vm, vk = s['volume_mesh_mm3'], s['volume_kernel_mm3']
        if s['solids'] and abs(vm) > 0:
            check('kernel volume agrees with mesh volume (1 %)', abs(vk - vm) <= 0.01 * abs(vm), 'mesh %.1f, kernel %.1f mm3' % (vm, vk))
        unc = out['text']['uncertainty']
        if unc:
            # the larger of the two readings; a small allowance because the header value is rounded when written
            tm = max(s['max_tolerance_mm'], d['max_tolerance_mm'])
            check('header uncertainty not below the measured tolerance', max(unc) >= tm * (1 - 1e-6), 'declared %s mm, measured %.6f mm' % (max(unc), tm))
    else:
        check('strict read possible', False, out['strict_read']['error'])
    ref = s if strict is not None else d
    if a.expected_solids is not None:
        check('solid count', ref['solids'] == a.expected_solids, '%d found, %d expected' % (ref['solids'], a.expected_solids))
    if a.expected_faces is not None:
        check('face count', ref['faces'] == a.expected_faces, '%d found, %d expected' % (ref['faces'], a.expected_faces))
    if a.require_closed:
        check('closed', ref['free_edges'] == 0 and ref['edges_on_more_than_two_faces'] == 0,
              '%d free edges, %d edges on more than two faces' % (ref['free_edges'], ref['edges_on_more_than_two_faces']))
    if a.max_tolerance is not None:
        check('largest tolerance', ref['max_tolerance_mm'] <= a.max_tolerance, '%.6f mm against %.6f mm' % (ref['max_tolerance_mm'], a.max_tolerance))
    if a.allow_small_faces is not None:
        check('small faces', ref['faces_under_small_area'] <= a.allow_small_faces,
              '%d under %.3g mm2 (smallest %.4g mm2)' % (ref['faces_under_small_area'], a.min_face_area, ref['smallest_face_mm2']))
    out['checks'] = checks
    out['passed'] = all(c['passed'] for c in checks)
    if not out['passed'] and code == 0:
        code = 2
    txt = json.dumps(out, indent=1)
    if a.output:
        Path(a.output).write_text(txt, encoding='utf-8')
    for c in checks:
        print('%s  %s: %s' % ('PASS' if c['passed'] else 'FAIL', c['check'], c['detail']))
    t = out['text']
    print('text: schema %s, %d product(s), %d layer(s), %d of %d faces named, %.1f MB' % (t['schema'], len(t['products']), len(t['layers']), t['named_faces'], t['advanced_faces'], t['size_mb']))
    print('AUDIT PASSED' if out['passed'] else 'AUDIT FAILED')
    return code


if __name__ == '__main__':
    raise SystemExit(main())
