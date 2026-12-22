"""Vectorised root finding on a field oracle: every iteration is ONE oracle round trip."""
import numpy as np


class SolveError(RuntimeError):
    pass


def bracket_root(fn, a, b, xtol=2e-7, ftol=1e-7, maxit=40, what="root"):
    """Roots of fn on [a, b] (arrays), fn(a) and fn(b) of opposite sign. Chandrupatla's method
    (inverse quadratic interpolation with a bisection safeguard), vectorised; every iteration is
    one call of fn on the full array. Stops when the bracket is below xtol or |f| below ftol."""
    b_ = np.array(a, float)
    a_ = np.array(b, float)
    fa, fb = fn(a_), fn(b_)
    bad = np.sign(fa) * np.sign(fb) > 0
    if bad.any():
        raise SolveError("%s: %d of %d intervals do not bracket a sign change (e.g. f=%g, %g)" % (
            what, bad.sum(), bad.size, fb[bad].flat[0], fa[bad].flat[0]))
    a, b = a_, b_
    c, fc = a.copy(), fa.copy()
    t = np.full(a.shape, 0.5)
    xm = np.where(np.abs(fa) < np.abs(fb), a, b)
    fm = np.where(np.abs(fa) < np.abs(fb), fa, fb)
    done = (np.abs(fm) < ftol) | (np.abs(b - a) < xtol)
    for it in range(maxit):
        if done.all():
            return xm
        xt = np.where(done, xm, a + t * (b - a))
        ft = fn(xt)
        same = np.sign(ft) == np.sign(fa)
        c_n = np.where(same, a, b)
        fc_n = np.where(same, fa, fb)
        b_n = np.where(same, b, a)
        fb_n = np.where(same, fb, fa)
        upd = ~done
        c, fc = np.where(upd, c_n, c), np.where(upd, fc_n, fc)
        b, fb = np.where(upd, b_n, b), np.where(upd, fb_n, fb)
        a, fa = np.where(upd, xt, a), np.where(upd, ft, fa)
        lower = np.abs(fa) < np.abs(fb)
        xm = np.where(upd, np.where(lower, a, b), xm)
        fm = np.where(upd, np.where(lower, fa, fb), fm)
        tol = 4 * np.finfo(float).eps * np.abs(xm) + 0.5 * xtol
        width = np.abs(b - a)
        with np.errstate(divide="ignore", invalid="ignore"):
            tlim = np.where(width > 0, tol / width, 1.0)
            done = done | (tlim > 0.5) | (np.abs(fm) < ftol)
            xi = (a - b) / (c - b)
            phi = (fa - fb) / (fc - fb)
            iqi = (phi ** 2 < xi) & ((1 - phi) ** 2 < 1 - xi)
            tq = fa / (fb - fa) * fc / (fb - fc) + (c - a) / (b - a) * fa / (fc - fa) * fb / (fc - fb)
        t = np.where(iqi & np.isfinite(tq), tq, 0.5)
        t = np.clip(t, np.minimum(tlim, 0.5), 1 - np.minimum(tlim, 0.5))
    if not done.all():
        raise SolveError("%s: %d of %d roots not converged (worst |f| %.3g)" % (what, (~done).sum(), done.size, np.abs(fm[~done]).max()))
    return xm


def scan_bracket(fn, lo, hi, n=24, first=True, what="scan", want=None):
    """Sample fn at n points between lo and hi (arrays) and return the first (or last) interval
    with a sign change. want = +1 looks for a change from negative to positive, -1 the opposite."""
    lo = np.asarray(lo, float)[..., None]
    hi = np.asarray(hi, float)[..., None]
    s = np.linspace(0.0, 1.0, n)
    X = lo + (hi - lo) * s
    F = fn(X)
    sg = np.sign(F)
    ch = sg[..., :-1] * sg[..., 1:] <= 0
    if want is not None:
        ch &= (sg[..., 1:] * want >= 0) & (sg[..., :-1] * want <= 0)
    none = ~ch.any(-1)
    if none.any():
        w = np.argwhere(none)
        raise SolveError("%s: no sign change on %d of %d rays (f range %g..%g); first rays %s, f along the first: %s" % (
            what, none.sum(), none.size, F[none].min(), F[none].max(), w[:6].tolist(),
            np.array2string(F[tuple(w[0])][:: max(1, F.shape[-1] // 10)], precision=3)))
    idx = ch.argmax(-1) if first else ch.shape[-1] - 1 - ch[..., ::-1].argmax(-1)
    a = np.take_along_axis(X, idx[..., None], -1)[..., 0]
    b = np.take_along_axis(X, idx[..., None] + 1, -1)[..., 0]
    return a, b


def ray_root(field, O, D, lo, hi, nscan=0, first=True, want=None, what="ray", **kw):
    """Point O + s D with field = 0, s in [lo, hi]. O, D (..., 3); lo, hi scalars or arrays."""
    O, D = np.asarray(O, float), np.asarray(D, float)
    shp = np.broadcast_shapes(O.shape[:-1], D.shape[:-1])
    lo = np.broadcast_to(np.asarray(lo, float), shp)
    hi = np.broadcast_to(np.asarray(hi, float), shp)
    fn = lambda s: field(O[..., None, :] + s[..., None] * D[..., None, :]) if s.ndim > len(shp) else field(O + s[..., None] * D)
    if nscan:
        lo, hi = scan_bracket(fn, lo, hi, nscan, first=first, what=what, want=want)
    s = bracket_root(fn, lo, hi, what=what, **kw)
    return O + s[..., None] * D, s
