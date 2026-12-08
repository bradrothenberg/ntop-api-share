"""Numerics for blend surfaces traced on a model's blended field (numpy only, lengths in mm).

A model joins two bodies with fields a and b (negative inside) by a smooth union of width k. The blend surface is the
zero set of the blended field inside the band |a - b| < k; outside the band the field equals min(a, b) and the sharp
solid is already exact.

sminq below is ONE blend formula (a compact quartic smooth minimum), given as a working example. Read the formula
your model really uses, or calibrate it on the field (at the corner a = b = 0 this formula gives F = -3k/16, so
k = -16/3 F there). Pass your own formula as `blend=` and everything else stays the same.

  sminq(a, b, k)                 the blended field from the two body fields
  profile(k, n)                  points (a, b) of the blend cross-section, contact on B to contact on A
  newton(fun, x0, free)          vectorised Newton on field equations, finite-difference Jacobian, active set
  bisect(fun, lo, hi)            vectorised bisection
  arc(P)                         normalised chord length along rows of points (parameters for interp_surface)

Run this file for a self-check."""
import numpy as np


def sminq(a, b, k):
    q = np.maximum(1.0 - np.abs(a - b) / k, 0.0)
    return np.minimum(a, b) - q ** 3 * (4.0 - q) * k / 16.0


def profile_at(psi, k, blend=sminq):
    """(a, b) on the blend profile blend(a, b, k) = 0 at angle psi about the point (k, k)."""
    psi = np.asarray(psi, float)
    c, s = np.cos(psi), np.sin(psi)
    lo = np.zeros_like(psi); hi = np.full_like(psi, 1.5 * k)
    for _ in range(60):
        r = 0.5 * (lo + hi)
        v = blend(k - r * c, k - r * s, k)                  # positive near (k, k), negative beyond the curve
        lo = np.where(v > 0, r, lo); hi = np.where(v > 0, hi, r)
    r = 0.5 * (lo + hi)
    return k - r * c, k - r * s


def profile(k, n=33, cluster=0.0, blend=sminq):
    """Points of the blend profile from the contact on B (a = k, b = 0) to the contact on A (a = 0, b = k).
    Returns psi [n], a [n], b [n]; psi is pi/2 at the B contact and 0 at the A contact. cluster > 0 puts more points
    towards both contacts, where the surface leaves the bodies tangentially."""
    t = np.linspace(0.0, 1.0, n)
    if cluster:
        t = t + cluster * np.sin(2 * np.pi * t) / (2 * np.pi)
    psi = 0.5 * np.pi * (1.0 - t)
    return (psi,) + profile_at(psi, k, blend)


def newton(fun, x0, free, it=12, tol=1e-7, h=1e-4, damp=None):
    """Solve fun(x) = 0 for the free coordinates of every point at once.
    x0 [n, 3]; free: the columns of x that move (as many as fun returns values); fun(x [m, 3]) -> [m, len(free)].
    Typical row solve: fun returns (field_a(x) - a_target, field_b(x) - b_target) and two coordinates are free.
    Returns x and the residual per point. Points that do not converge keep a large residual: class them, do not
    force them (they are where the blend runs into something else)."""
    x = np.array(x0, float); n = len(x); m = len(free)
    act = np.ones(n, bool); res = np.full(n, np.inf)
    for _ in range(it):
        idx = np.where(act)[0]
        if len(idx) == 0:
            break
        xa = x[idx]
        Q = [xa]
        for j in free:
            e = np.zeros(3); e[j] = h
            Q.append(xa + e)
        V = np.asarray(fun(np.concatenate(Q))).reshape(m + 1, len(idx), m)
        f0 = V[0]
        J = np.stack([(V[j + 1] - f0) / h for j in range(m)], 2)
        res[idx] = np.abs(f0).max(1)
        try:
            dx = np.linalg.solve(J, -f0[..., None])[..., 0]
        except np.linalg.LinAlgError:
            dx = np.stack([np.linalg.lstsq(J[q], -f0[q], rcond=None)[0] for q in range(len(idx))])
        if damp:
            s = np.minimum(1.0, damp / np.maximum(np.abs(dx).max(1), 1e-30)); dx = dx * s[:, None]
        mv = res[idx] > tol
        for c_, j in enumerate(free):
            x[idx[mv], j] += dx[mv, c_]
        act[idx[~mv]] = False
    if act.any():
        idx = np.where(act)[0]
        res[idx] = np.abs(np.asarray(fun(x[idx])).reshape(len(idx), m)).max(1)
    return x, res


def bisect(fun, lo, hi, it=40):
    """Vectorised bisection of fun on [lo, hi] (fun(lo) and fun(hi) of opposite sign)."""
    lo = np.array(lo, float); hi = np.array(hi, float)
    flo = fun(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi); fm = fun(mid)
        same = np.sign(fm) == np.sign(flo)
        lo = np.where(same, mid, lo); hi = np.where(same, hi, mid)
    return 0.5 * (lo + hi)


def arc(P):
    """Cumulative chord length along axis -2 of points [..., n, 3], normalised to [0, 1]; and the total length."""
    d = np.linalg.norm(np.diff(P, axis=-2), axis=-1)
    s = np.concatenate([np.zeros(d.shape[:-1] + (1,)), np.cumsum(d, -1)], -1)
    return s / np.maximum(s[..., -1:], 1e-30), s[..., -1]


if __name__ == '__main__':
    k = 10.0
    psi, a, b = profile(k, 33)
    ok = True
    r = np.abs(sminq(a, b, k)).max(); ok &= r < 1e-9
    print('profile on the blend field: worst residual %.1e mm' % r)
    ok &= abs(a[0] - k) < 1e-9 and abs(b[0]) < 1e-9 and abs(a[-1]) < 1e-9 and abs(b[-1] - k) < 1e-9
    print('contacts: B at (a, b) = (%.6f, %.6f), A at (%.6f, %.6f)' % (a[0], b[0], a[-1], b[-1]))
    kk = -16.0 / 3.0 * sminq(0.0, 0.0, k); ok &= abs(kk - k) < 1e-12
    print('width read back from the corner value: %.6f mm' % kk)
    # two planes meeting at 90 degrees: a = -x, b = -z (material where both negative is the union x > 0 or z > 0)
    fa = lambda X: -X[:, 0]; fb = lambda X: -X[:, 2]
    y = np.linspace(0, 50, 6)
    rows = []
    for ai, bi in zip(a, b):
        x0 = np.c_[np.full(6, -1.0), y, np.full(6, -1.0)]
        X, res = newton(lambda X: np.c_[fa(X) - ai, fb(X) - bi], x0, free=[0, 2])
        ok &= res.max() < 1e-7
        rows.append(X)
    R = np.array(rows)
    ok &= np.abs(sminq(fa(R.reshape(-1, 3)), fb(R.reshape(-1, 3)), k)).max() < 1e-7
    print('rows solved on two plane fields: %d points, all on the blended field' % R[..., 0].size)
    print('PASS' if ok else 'FAIL')
    raise SystemExit(0 if ok else 1)
