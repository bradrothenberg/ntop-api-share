"""Fit a surface through points solved on the field, and refine it where the field says it is off.

Cache       results of a stage kept on disk, thrown away when the design's parameters change
mid_error   |field| on a fitted surface between its data points (the honest fit error)
refine      solve -> interpolate -> measure -> split the intervals that carry the error -> repeat
split_u     cut an interpolated surface exactly at a parameter (knot insertion)
blend_active  where a blend moves the surface (decides where designed boundaries may run)
"""
import json, os, time
import numpy as np
from scipy.interpolate import BSpline

from brep import Surf, interp_surf


class Cache:
    """Stage results as .npz files in workdir. `stamp` is everything the results depend on (the
    design's parameters, tolerances): if it differs from the stamp on disk, the old files are
    deleted first, so a stale result from other parameters is never reused."""

    def __init__(self, workdir, stamp, log=print):
        self.wd, self.log, self.timing = os.path.abspath(workdir), log, {}
        os.makedirs(self.wd, exist_ok=True)
        cur = json.dumps(stamp, sort_keys=True, default=float)
        f = os.path.join(self.wd, "stamp.json")
        if os.path.exists(f) and open(f).read() != cur:
            for n in os.listdir(self.wd):
                if n.endswith(".npz"):
                    os.remove(os.path.join(self.wd, n))
        open(f, "w").write(cur)

    def has(self, name):
        return os.path.exists(os.path.join(self.wd, name + ".npz"))

    def __call__(self, name, fn):
        """fn() -> dict of arrays (and plain values). Run once, then read from disk."""
        f = os.path.join(self.wd, name + ".npz")
        if os.path.exists(f):
            d = dict(np.load(f, allow_pickle=True))
            return {k: (v.item() if v.dtype == object and v.shape == () else v) for k, v in d.items()}
        t = time.time()
        d = fn()
        np.savez(f, **{k: np.asarray(v, dtype=object) if isinstance(v, dict) else v for k, v in d.items()})
        self.timing[name] = round(time.time() - t, 1)
        self.log("stage %s: %.1f s" % (name, time.time() - t))
        return d


def mid_error(S, field, pu, pv):
    """Worst |field| on surface S at the mid points of its data grid, in both directions.
    field: f(P (..., 3)) -> (...) in mm. Returns a dict:
      e        the worst value
      eu, ev   worst value per u interval / per v interval (what to split)
      eu_b, ev_b   the same along the surface's own edges only (edges are shared with other faces)
      ev_n     per v interval, measured on the data rows only
      euv      the values at the cell centres"""
    pu, pv = np.asarray(pu, float), np.asarray(pv, float)
    um, vm = 0.5 * (pu[1:] + pu[:-1]), 0.5 * (pv[1:] + pv[:-1])
    ev_ = lambda P_: np.abs(field(P_))
    f1 = ev_(S(um, pv, grid=True))
    f2 = ev_(S(pu, vm, grid=True))
    f3 = ev_(S(um, vm, grid=True))
    return dict(eu=np.maximum(f1.max(1), f3.max(1)), ev=np.maximum(f2.max(0), f3.max(0)), e=float(max(f1.max(), f2.max(), f3.max())), euv=f3,
                eu_b=np.maximum(f1[:, 0], f1[:, -1]), ev_b=np.maximum(f2[0, :], f2[-1, :]), ev_n=f2.max(0))


def refine(solve, pu, pv, field, tol, name="", edge_tol=None, max_rounds=5, max_points=60000, symmetric_u=False, cache=None, log=print):
    """Surface through a grid of solved points, refined until the field on it is within tol.

    solve(pu, pv) -> points [len(pu), len(pv), 3] on the surface (one or a few oracle round trips).
    field(P) -> field values there, to measure the fit between the data points.
    Each round splits only the intervals whose mid points are off by more than 0.6 tol (and, with
    edge_tol, the intervals whose surface edges are off by more than 0.6 edge_tol). symmetric_u
    keeps the u sites symmetric about 0. The loop stops at max_rounds or max_points whether or not
    the target is met: read `converged` in the returned info and report it.
    Returns (surface, pu, pv, points, info)."""
    pu, pv = np.asarray(pu, float), np.asarray(pv, float)
    for rnd in range(max_rounds):
        run = lambda: dict(P=solve(pu, pv), pu=pu, pv=pv)
        d = cache("%s_r%d" % (name, rnd), run) if cache else run()
        pu, pv, P = d["pu"], d["pv"], d["P"]
        S = interp_surf(P, pu, pv, name)
        if cache and rnd < max_rounds - 1 and cache.has("%s_r%d" % (name, rnd + 1)):
            continue                                        # the next round is already solved
        e = cache("%s_err_r%d" % (name, rnd), lambda: mid_error(S, field, pu, pv)) if cache else mid_error(S, field, pu, pv)
        err = float(e["e"])
        eb = float(max(e["eu_b"].max(), e["ev_b"].max()))
        ok = err <= tol and (edge_tol is None or eb <= edge_tol)
        if ok or rnd == max_rounds - 1 or len(pu) * len(pv) > max_points:
            break
        lim = max(0.6 * tol, 0.15 * err)
        more_u, more_v = e["eu"] > lim, e["ev"] > lim
        if edge_tol is not None:
            more_u = more_u | (e["eu_b"] > 0.6 * edge_tol)
            more_v = more_v | (e["ev_b"] > 0.6 * edge_tol)
        if not (more_u.any() or more_v.any()):
            break
        new_u = 0.5 * (pu[1:] + pu[:-1])[more_u]
        if symmetric_u:
            new_u = np.concatenate([new_u, -new_u])
        pu = np.unique(np.concatenate([pu, new_u]))
        pv = np.unique(np.concatenate([pv, 0.5 * (pv[1:] + pv[:-1])[more_v]]))
    info = dict(grid=[len(pu), len(pv)], mid_error_mm=err, edge_error_mm=eb, rounds=rnd + 1, converged=bool(ok))
    log("%s: %d x %d points after %d rounds, fit error between points %.4f mm (on its edges %.4f)%s" % (
        name, len(pu), len(pv), rnd + 1, err, eb, "" if ok else "  [target not met]"))
    return S, pu, pv, P, info


def split_u(S, u0):
    """Cut a cubic interpolated surface exactly at u = u0 (knot insertion): (part below, part above).
    Use it where two faces of one surface must meet in an edge (a ridge line of the layout): both
    parts are the same surface, so the edge is exact."""
    b = BSpline(S.tu, S.P, 3)
    mult = int(np.sum(np.abs(S.tu - u0) < 1e-12))
    b2 = b.insert_knot(u0, 3 - mult) if mult < 3 else b
    t2, c2 = b2.t, b2.c[: len(b2.t) - 4]
    j = np.where(np.abs(t2 - u0) < 1e-12)[0]
    i = j[0] - 1                                           # the pole interpolated at u0
    lo = Surf(c2[: i + 1], np.concatenate([t2[: j[0]], [u0] * 4]), S.tv, 3, S.dv, name=S.name + "_lo")
    up = Surf(c2[i:], np.concatenate([[u0] * 4, t2[j[-1] + 1:]]), S.tv, 3, S.dv, name=S.name + "_up")
    return lo, up


def blend_active(f_sharp, f_blended, tau=1e-6):
    """True where a smooth union moves the surface: the blended field is lower than the sharp union
    by more than tau (mm). f_sharp is the minimum of the fields of the bodies before the blend.
    Designed face boundaries must run where this is False, with a margin."""
    return np.asarray(f_sharp) - np.asarray(f_blended) > tau


def bisect_onset(active, lo, hi, iters=24):
    """Vectorised bisection for the place where `active` switches off: active(lo) True, active(hi)
    False (arrays). Each iteration is one call of active on the whole array. Returns the first
    inactive position found (on the `hi` side)."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        a = active(mid)
        lo, hi = np.where(a, mid, lo), np.where(a, hi, mid)
    return hi
