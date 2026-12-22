"""B-rep assembly with explicit boundaries (OpenCascade through OCP). Lengths in mm.

Every face is a surface plus loops of boundary curves that are given IN THE SURFACE'S OWN
PARAMETER SPACE (pcurves). Each edge carries an explicit 3D curve with the same parameter as
its pcurve and a measured tolerance, so nothing is left for the kernel to guess: no booleans,
no projection, no healing. Faces are then sewn; the boundaries coincide by construction.
"""
import os, sys
import numpy as np
from scipy.interpolate import make_interp_spline, BSpline

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import occ_kit as occ                                              # noqa: E402
from occ_kit import st                                             # noqa: E402

from OCP.gp import gp_Pnt, gp_Pnt2d, gp_Pln, gp_Ax3, gp_Dir       # noqa: E402
from OCP.collections import (Array1_double, Array1_int, Array1_gp_Pnt, Array1_gp_Pnt2d,   # noqa: E402
                             Array2_gp_Pnt, Array2_double)
from OCP.Geom import Geom_BSplineSurface, Geom_BSplineCurve, Geom_Plane    # noqa: E402
from OCP.Geom2d import Geom2d_BSplineCurve                                 # noqa: E402
from OCP.BRep import BRep_Builder, BRep_Tool                               # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace  # noqa: E402
from OCP.TopLoc import TopLoc_Location                                     # noqa: E402
from OCP.TopoDS import TopoDS                                              # noqa: E402
from OCP.BRepCheck import BRepCheck_Analyzer                               # noqa: E402
from OCP.ShapeFix import ShapeFix_ShapeTolerance                           # noqa: E402
from OCP.TopAbs import TopAbs_EDGE, TopAbs_VERTEX                          # noqa: E402


# ------------------------------------------------------------------------------------------------
# numpy-side splines (so every surface can be evaluated without the kernel)
# ------------------------------------------------------------------------------------------------
def knots_mults(t):
    u, m = np.unique(np.round(np.asarray(t, float), 12), return_counts=True)
    return u, m


class Surf:
    """Tensor-product B-spline surface (optionally rational): numpy evaluation + OCC handle."""

    def __init__(self, poles, tu, tv, du, dv, weights=None, name=""):
        self.P = np.asarray(poles, float)
        self.tu, self.tv, self.du, self.dv = np.asarray(tu, float), np.asarray(tv, float), du, dv
        self.W = None if weights is None else np.asarray(weights, float)
        self.name = name
        self._h = None

    @property
    def dom(self):
        return (self.tu[self.du], self.tu[-self.du - 1], self.tv[self.dv], self.tv[-self.dv - 1])

    def __call__(self, u, v, grid=False):
        """Points at (u, v) pairs (broadcast) or on the grid u x v."""
        u, v = np.asarray(u, float), np.asarray(v, float)
        if grid:
            Bu = BSpline.design_matrix(np.clip(u, *self.dom[:2]), self.tu, self.du).toarray()
            Bv = BSpline.design_matrix(np.clip(v, *self.dom[2:]), self.tv, self.dv).toarray()
            if self.W is None:
                return np.einsum("jl,ild->ijd", Bv, np.einsum("ik,kld->ild", Bu, self.P))
            num = np.einsum("ik,jl,kl,kld->ijd", Bu, Bv, self.W, self.P)
            return num / np.einsum("ik,jl,kl->ij", Bu, Bv, self.W)[..., None]
        shp = np.broadcast_shapes(u.shape, v.shape)
        uu, vv = np.broadcast_to(u, shp).ravel(), np.broadcast_to(v, shp).ravel()
        Bu = BSpline.design_matrix(np.clip(uu, *self.dom[:2]), self.tu, self.du).toarray()
        Bv = BSpline.design_matrix(np.clip(vv, *self.dom[2:]), self.tv, self.dv).toarray()
        if self.W is None:
            out = np.einsum("nk,nl,kld->nd", Bu, Bv, self.P)
        else:
            out = np.einsum("nk,nl,kl,kld->nd", Bu, Bv, self.W, self.P) / np.einsum("nk,nl,kl->n", Bu, Bv, self.W)[:, None]
        return out.reshape(shp + (3,))

    def deriv(self, u, v, h=1e-6):
        """Numerical first derivatives (dS/du, dS/dv) at (u, v) pairs; h relative to the domain."""
        u0, u1, v0, v1 = self.dom
        hu, hv = h * (u1 - u0), h * (v1 - v0)
        u, v = np.asarray(u, float), np.asarray(v, float)
        ua, ub = np.clip(u - hu, u0, u1), np.clip(u + hu, u0, u1)
        va, vb = np.clip(v - hv, v0, v1), np.clip(v + hv, v0, v1)
        return ((self(ub, v) - self(ua, v)) / (ub - ua)[..., None], (self(u, vb) - self(u, va)) / (vb - va)[..., None])

    def normal(self, u, v):
        a, b = self.deriv(u, v)
        n = np.cross(a, b)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def occ(self):
        if self._h is None:
            nu, nv = self.P.shape[:2]
            P = Array2_gp_Pnt(1, nu, 1, nv)
            for i in range(nu):
                for j in range(nv):
                    P.SetValue(i + 1, j + 1, gp_Pnt(*[float(x) for x in self.P[i, j]]))
            ku, mu = knots_mults(self.tu)
            kv, mv = knots_mults(self.tv)
            a = lambda x, T: _arr(x, T)
            if self.W is None:
                self._h = Geom_BSplineSurface(P, a(ku, float), a(kv, float), a(mu, int), a(mv, int), self.du, self.dv, False, False)
            else:
                W = Array2_double(1, nu, 1, nv)
                for i in range(nu):
                    for j in range(nv):
                        W.SetValue(i + 1, j + 1, float(self.W[i, j]))
                self._h = Geom_BSplineSurface(P, W, a(ku, float), a(kv, float), a(mu, int), a(mv, int), self.du, self.dv, False, False)
        return self._h

    @property
    def npoles(self):
        return self.P.shape[0] * self.P.shape[1]


def _arr(x, T):
    A = (Array1_double if T is float else Array1_int)(1, len(x))
    for i, v in enumerate(x):
        A.SetValue(i + 1, T(v))
    return A


def interp_surf(pts, pu, pv, name="", ku=3, kv=3):
    """Surface through a grid pts [nu, nv, 3] at parameters pu, pv (not-a-knot cubic)."""
    ku, kv = min(ku, len(pu) - 1), min(kv, len(pv) - 1)
    a = make_interp_spline(np.asarray(pu, float), np.asarray(pts, float), k=ku, axis=0)
    b = make_interp_spline(np.asarray(pv, float), a.c, k=kv, axis=1)
    return Surf(np.moveaxis(np.asarray(b.c), 0, 1), a.t, b.t, ku, kv, name=name)


class FoldError(RuntimeError):
    """Rows of points that turn back on themselves: no interpolation can make a regular surface of them."""


class LayoutError(RuntimeError):
    """The design does not fit the fixed face layout. Raise it with the reason; never work around it silently."""


def _bad_intervals(M, ls, eh, margin, changed=None):
    """Intervals where a cubic with end tangents M may run backwards. eh is the forward direction
    of each interval and ls the speed of its secant in that direction. The three control vectors
    of the cubic's derivative are M0, 3c - M0 - M1, M1: all pointing forward is sufficient.
    A spline tangent must point forward by a margin; a tangent that was already shortened (it sits
    between a slow and a fast interval, so it is small against the fast one) only has to point forward."""
    b0 = (M[:-1] * eh).sum(-1)
    b2 = (M[1:] * eh).sum(-1)
    b1 = 3.0 * ls - b0 - b2
    lim = margin * ls
    if changed is None:
        l0 = l2 = lim
    else:
        l0, l2 = np.where(changed[:-1], 0.0, lim), np.where(changed[1:], 0.0, lim)
    return (ls > 0) & ((b0 <= l0) | (b1 < lim) | (b2 <= l2))


def rib_spline(x, Y, E=None, margin=0.05, cap=1.4):
    """Cubic interpolant of the rows Y[k] at parameters x[k] (axis 0) that never runs backwards.

    Forward is the direction E[k] at each node (for a patch of ribs: across the ribs, see
    thin_ribs); without E it is the chord to the next node. The result is the usual not-a-knot
    spline wherever that spline moves forward. Where it does not (rows that advance unevenly make
    a C2 cubic overshoot and fold the surface), the tangents at the two ends of the offending
    intervals are replaced by the three-point tangent, shortened until its forward speed is at
    most `cap` times the slower neighbouring secant. The result is C1 at those nodes and their
    neighbours (double knots) and identical to the spline everywhere else.
    Returns (knots, coefficients, number of nodes with a new tangent)."""
    x, Y = np.asarray(x, float), np.asarray(Y, float)
    n = len(x) - 1
    sp = make_interp_spline(x, Y, k=min(3, n), axis=0)
    if n < 4:
        return sp.t, np.asarray(sp.c), 0
    ex = (slice(None),) + (None,) * (Y.ndim - 1)
    h = np.diff(x)
    c = np.diff(Y, axis=0) / h[ex]
    if E is None:
        eh = c
    else:
        eh = np.asarray(E, float)[:-1] + np.asarray(E, float)[1:]
    en = np.linalg.norm(eh, axis=-1)
    eh = eh / np.where(en > 0, en, 1.0)[..., None]
    ls = (c * eh).sum(-1)                                          # forward speed of each secant
    still = np.linalg.norm(c, axis=-1) * h[ex[:Y.ndim - 1]] <= 1e-9   # points shared by both ribs (a fan apex)
    if (ls[~still] <= 0).any():
        k = np.argwhere((ls <= 0) & ~still)[0]
        raise FoldError("ribs %d and %d cross (row %s)" % (k[0], k[0] + 1, list(k[1:])))
    ls = np.where(still, 0.0, ls)
    M = sp.derivative()(x)
    if not _bad_intervals(M, ls, eh, margin).any():
        return sp.t, np.asarray(sp.c), 0
    w = (h[1:] / (h[:-1] + h[1:]))[ex]                           # three-point tangent at the interior nodes
    Pt = np.empty_like(M)
    Pt[1:-1] = w * c[:-1] + (1.0 - w) * c[1:]
    Pt[0], Pt[-1] = c[0], c[-1]
    big = np.full(M.shape[:-1], np.inf)                           # an interval without advance puts no limit on its nodes
    lsl = np.where(ls > 0, ls, np.inf)
    lim = big.copy()
    lim[:-1] = np.minimum(lim[:-1], lsl)
    lim[1:] = np.minimum(lim[1:], lsl)
    fwd = np.full(M.shape[:-1], -np.inf)                          # forward speed of the three-point tangent, the larger of both sides
    fwd[:-1] = np.maximum(fwd[:-1], (Pt[:-1] * eh).sum(-1))
    fwd[1:] = np.maximum(fwd[1:], (Pt[1:] * eh).sum(-1))
    fac = np.where(np.isfinite(lim) & (fwd > cap * lim), cap * lim / np.where(fwd > 0, fwd, 1.0), 1.0)
    Lt = Pt * fac[..., None]
    changed = np.zeros(M.shape[:-1], bool)
    while True:
        bad = _bad_intervals(M, ls, eh, margin, changed)
        if not bad.any():
            break
        nodes = np.zeros_like(changed)
        nodes[:-1] |= bad
        nodes[1:] |= bad
        new = nodes & ~changed
        if not new.any():
            k = np.argwhere(bad)[0]
            raise FoldError("no forward tangent between ribs %d and %d (row %s): %d intervals" % (k[0], k[0] + 1, list(k[1:]), int(bad.sum())))
        M = np.where(new[..., None], Lt, M)
        changed |= new
    F = changed.reshape(n + 1, -1).any(1)
    D = F.copy()                                                  # C1 only at the changed nodes and at their neighbours
    D[:-1] |= F[1:]
    D[1:] |= F[:-1]
    Di = np.where(D[1:-1])[0] + 1
    t = np.concatenate([[x[0]] * 4, np.sort(np.concatenate([x[1:-1], x[Di]])), [x[-1]] * 4])
    C = _hermite_solve(x, Y, t, np.concatenate([[0], Di, [n]]), M)
    Mc = BSpline(t, C, 3).derivative()(x)
    left = _bad_intervals(Mc, ls, eh, 0.5 * margin, changed)
    if left.any():
        raise FoldError("the shape-preserving interpolation still runs backwards (%d intervals)" % int(left.sum()))
    return t, C, int(F.sum())


def _hermite_solve(x, Y, t, dn, M):
    """Coefficients of the cubic spline on knots t with the values Y at every node x and the first
    derivatives M[dn] at the nodes dn (both ends and every double knot)."""
    nb = len(t) - 4
    A0 = BSpline.design_matrix(x, t, 3).toarray()
    A1 = BSpline(t, np.eye(nb), 3).derivative()(x[dn])
    h = np.diff(x)
    sc = np.array([min(h[max(k - 1, 0)], h[min(k, len(h) - 1)]) for k in dn])       # derivative rows scaled to the size of value rows
    A = np.vstack([A0, A1 * sc[:, None]])
    rhs = np.concatenate([Y.reshape(len(x), -1), M[dn].reshape(len(dn), -1) * sc[:, None]], 0)
    C = np.linalg.solve(A, rhs)
    res = np.abs(A @ C - rhs).max()
    if not np.isfinite(res) or res > 1e-7:
        raise FoldError("shape-preserving interpolation: the system is not solved (residual %.2e)" % res)
    return C.reshape((nb,) + Y.shape[1:])


def thin_ribs(G, forced=(), margin=0.02):
    """Ribs to keep so that no two neighbouring ribs of G [ribs, points, 3] cross: (indices, E).

    Ribs leave a rim along its normal. Where that normal swings back (a slight concave dip in the
    rim surface is enough: 1 mrad over a rib one metre long is a millimetre), later ribs fall
    behind earlier ones and a surface through all of them overlaps itself. Walking along
    the ribs, a rib is kept only if every one of its points lies ahead of the last kept rib, by at
    least `margin` times the step of the first row (the rim). Ahead is measured across the ribs,
    in the direction the patch advances over a wide window; E holds that direction for every kept
    rib and row. Ribs in `forced` (and the two ends) are always kept: ribs before them are dropped
    instead."""
    n, m = G.shape[:2]
    forced = set(int(k) for k in forced) | {0, n - 1}
    tau = np.gradient(G, axis=1)
    tau /= np.maximum(np.linalg.norm(tau, axis=-1, keepdims=True), 1e-300)
    W = max(3, n // 12)
    k = np.arange(n)
    D = G[np.clip(k + W, 0, n - 1)] - G[np.clip(k - W, 0, n - 1)]
    e = D - (D * tau).sum(-1, keepdims=True) * tau                  # forward, across the rib
    en = np.linalg.norm(e, axis=-1, keepdims=True)
    e = np.where(en > 1e-9, e / np.maximum(en, 1e-300), 0.0)

    def ahead(a, b):
        d = G[b] - G[a]
        lam = (d * (e[a] + e[b])).sum(-1) * 0.5
        far = np.linalg.norm(d, axis=-1) > 1e-9                     # points shared by both ribs (a fan apex) do not count
        return bool((lam[far] > max(margin * lam[0], 1e-6)).all())
    keep = [0]
    for k in range(1, n):
        if ahead(keep[-1], k):
            keep.append(k)
        elif k in forced:
            while len(keep) > 1 and keep[-1] not in forced and not ahead(keep[-1], k):
                keep.pop()
            if not ahead(keep[-1], k):
                raise FoldError("rib %d must be kept but lies behind rib %d" % (k, keep[-1]))
            keep.append(k)
    keep = np.array(keep)
    return keep, e[keep]


def rib_surf(pts, pu, pv, name="", E=None):
    """Surface through a grid pts [nu, nv, 3] like interp_surf, with rib_spline across the ribs (u).
    Returns (surface, number of ribs whose tangent was replaced)."""
    tu, C, nfix = rib_spline(pu, pts, E)
    b = make_interp_spline(np.asarray(pv, float), C, k=min(3, len(pv) - 1), axis=1)
    return Surf(np.moveaxis(np.asarray(b.c), 0, 1), tu, b.t, 3, min(3, len(pv) - 1), name=name), nfix


def fold_count(S, pu, pv, sub=4):
    """Number of sample points where surface S moves backwards across its ribs (dS/du against the
    chord between neighbouring ribs) or where its normal flips. 0 for a regular patch."""
    pu, pv = np.asarray(pu, float), np.asarray(pv, float)
    f = (np.arange(sub) + 0.5) / sub
    um = (pu[:-1, None] + f[None, :] * np.diff(pu)[:, None]).ravel()
    vm = np.unique(np.concatenate([pv, 0.5 * (pv[1:] + pv[:-1])]))
    hu = 1e-4 * np.repeat(np.diff(pu), sub)
    a = (S(um + hu, vm, grid=True) - S(um - hu, vm, grid=True)) / (2 * hu)[:, None, None]
    ch = S(pu[1:], vm, grid=True) - S(pu[:-1], vm, grid=True)
    back = (a * np.repeat(ch, sub, axis=0)).sum(-1) <= 0
    hv = 1e-6 * (pv[-1] - pv[0])
    vc = np.clip(vm, pv[0] + hv, pv[-1] - hv)
    bv = (S(um, vc + hv, grid=True) - S(um, vc - hv, grid=True)) / (2 * hv)
    nrm = np.cross(a, bv)
    L = np.linalg.norm(nrm, axis=-1)
    flip = ((nrm[1:] * nrm[:-1]).sum(-1) < 0) & (L[1:] > 0) & (L[:-1] > 0)
    return int(back.sum()), int(flip.sum())


def plane_surf(origin, ex, ey, size, name=""):
    """Plane patch as a bilinear surface with parameters in mm along ex, ey (so pcurves are exact)."""
    o, ex, ey = (np.asarray(a, float) for a in (origin, ex, ey))
    P = np.array([[o - size * ex - size * ey, o - size * ex + size * ey], [o + size * ex - size * ey, o + size * ex + size * ey]])
    t = np.array([-size, -size, size, size], float)
    return Surf(P, t, t, 1, 1, name=name)


class Curve:
    """B-spline curve in 2D or 3D with numpy evaluation."""

    def __init__(self, poles, t, k):
        self.P, self.t, self.k = np.asarray(poles, float), np.asarray(t, float), k

    @classmethod
    def interp(cls, pts, params, k=3):
        pts = np.asarray(pts, float)
        k = min(k, len(pts) - 1)
        s = make_interp_spline(np.asarray(params, float), pts, k=k, axis=0)
        return cls(s.c, s.t, k)

    @classmethod
    def line(cls, a, b, t0=0.0, t1=1.0):
        return cls(np.array([a, b], float), np.array([t0, t0, t1, t1], float), 1)

    def __call__(self, x):
        return BSpline(self.t, self.P, self.k)(np.clip(np.asarray(x, float), self.t[self.k], self.t[-self.k - 1]))

    def deriv(self, x):
        return BSpline(self.t, self.P, self.k).derivative()(np.clip(np.asarray(x, float), self.t[self.k], self.t[-self.k - 1]))

    def reversed(self):
        """The same curve run the other way, with parameter -t."""
        return Curve(self.P[::-1], -self.t[::-1], self.k)

    @property
    def range(self):
        return float(self.t[self.k]), float(self.t[-self.k - 1])

    def occ(self):
        ku, mu = knots_mults(self.t)
        n = len(self.P)
        if self.P.shape[1] == 2:
            A = Array1_gp_Pnt2d(1, n)
            for i, p in enumerate(self.P):
                A.SetValue(i + 1, gp_Pnt2d(float(p[0]), float(p[1])))
            return Geom2d_BSplineCurve(A, _arr(ku, float), _arr(mu, int), self.k, False)
        A = Array1_gp_Pnt(1, n)
        for i, p in enumerate(self.P):
            A.SetValue(i + 1, gp_Pnt(*[float(x) for x in p]))
        return Geom_BSplineCurve(A, _arr(ku, float), _arr(mu, int), self.k, False)


# ------------------------------------------------------------------------------------------------
# faces with explicit boundaries
# ------------------------------------------------------------------------------------------------
class Boundary:
    """One boundary edge of a face, as a curve in the face's parameter space.

    uv     : (n, 2) parameter points along the edge, in loop order
    params : (n,) curve parameter of each point (defaults to cumulative 3D chord length)
    A straight parameter segment (iso line or any line) needs only its two end points with
    line=True: its 3D curve is then sampled densely enough to meet tol.
    """

    def __init__(self, uv, params=None, line=False, name="", c3=None):
        """c3: the 3D curve of the edge when it is given from outside (a Curve over the same
        parameter as params, e.g. the boundary row of the neighbouring patch): the edge then IS that
        curve, and only its curve in this surface's parameter space is computed here."""
        self.uv, self.params, self.line, self.name, self.c3 = np.asarray(uv, float), params, line, name, c3


def _graded(surf, uv, X, growth=0.3):
    """Re-sample the parameter polyline uv (3D points X) with smoothly graded spacing; ends kept."""
    d = np.linalg.norm(np.diff(X, axis=0), axis=1)
    keep = np.concatenate([[True], d > 1e-9])
    uv, X = uv[keep], X[keep]
    if len(uv) < 4:
        return uv, X
    d = np.linalg.norm(np.diff(X, axis=0), axis=1)
    L = np.concatenate([[0.0], np.cumsum(d)])
    h = np.minimum(np.concatenate([[d[0]], d]), np.concatenate([d, [d[-1]]]))      # wanted spacing at each node
    for i in range(1, len(h)):                                                   # spacing may grow by `growth` per unit length
        h[i] = min(h[i], h[i - 1] + growth * (L[i] - L[i - 1]))
    for i in range(len(h) - 2, -1, -1):
        h[i] = min(h[i], h[i + 1] + growth * (L[i + 1] - L[i]))
    h = np.maximum(h, 1e-5)
    s, out = 0.0, [0.0]
    while True:
        s += float(np.interp(s, L, h))
        if s >= L[-1] - 0.5 * float(np.interp(min(s, L[-1]), L, h)):
            break
        out.append(s)
        if len(out) > 20000:
            raise ValueError("edge re-sampling does not terminate")
    out.append(L[-1])
    Ln = np.array(out)
    from scipy.interpolate import PchipInterpolator                 # shape preserving: no overshoot between uneven nodes
    uvn = PchipInterpolator(L, uv, axis=0)(Ln)
    uvn[0], uvn[-1] = uv[0], uv[-1]
    return uvn, surf(uvn[:, 0], uvn[:, 1])


def _edge(surf: Surf, b: Boundary, tol_target):
    uv = b.uv
    iso_u = b.line and uv[0][0] == uv[-1][0]
    iso_v = b.line and uv[0][1] == uv[-1][1]
    if iso_u or iso_v:                           # iso-parametric line: the surface's own curve, exact
        k = 1 if iso_u else 0
        p0, p1 = sorted((float(uv[0][k]), float(uv[-1][k])))
        if p1 - p0 <= 0:
            raise ValueError("degenerate boundary %r on %r" % (b.name, surf.name))
        h = surf.occ()
        c3h = h.UIso(float(uv[0][0])) if iso_u else h.VIso(float(uv[0][1]))
        a2 = [uv[0][0], p0] if iso_u else [p0, uv[0][1]]
        b2 = [uv[0][0], p1] if iso_u else [p1, uv[0][1]]
        c2 = Curve.line(a2, b2, p0, p1)
        e = BRepBuilderAPI_MakeEdge(c3h, p0, p1).Edge()
        B = BRep_Builder()
        tol = 1e-7
        B.UpdateEdge(e, c2.occ(), surf.occ(), TopLoc_Location(), tol)
        B.Range(e, p0, p1)
        B.SameParameter(e, True)
        B.SameRange(e, True)
        ShapeFix_ShapeTolerance().SetTolerance(e, tol, TopAbs_EDGE)
        return e, 0.0
    if b.line:                                   # densify a straight pcurve until its 3D curve is accurate
        n = 9
        while True:
            s = np.linspace(0.0, 1.0, n)
            q = uv[0] + (uv[-1] - uv[0]) * s[:, None]
            X = surf(q[:, 0], q[:, 1])
            L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
            if L[-1] <= 0:
                raise ValueError("degenerate boundary %r on %r" % (b.name, surf.name))
            par = s * L[-1]
            c3 = Curve.interp(X, par)
            sm = 0.5 * (s[1:] + s[:-1])
            qm = uv[0] + (uv[-1] - uv[0]) * sm[:, None]
            dev = np.linalg.norm(c3(sm * L[-1]) - surf(qm[:, 0], qm[:, 1]), axis=1).max()
            if dev < tol_target or n > 1500:
                break
            n = 2 * n - 1
        c2 = Curve.line(uv[0], uv[-1], 0.0, L[-1])
        par0, par1 = 0.0, L[-1]
    elif b.c3 is not None:                       # the neighbour's own boundary curve: same curve, same parameter
        par = np.asarray(b.params, float)
        c3 = b.c3
        n = len(par) - 1
        gap = np.linalg.norm(c3(par) - surf(uv[:, 0], uv[:, 1]), axis=1).max()
        if gap > 5e-3:
            raise RuntimeError("boundary %r of %r: the given curve is %.2e mm away from the surface at its nodes" % (b.name, surf.name, gap))
        dbl = np.array([np.count_nonzero(c3.t == x) >= 2 for x in par[1:-1]], bool) if n > 1 else np.zeros(0, bool)
        t2 = np.concatenate([[par[0]] * 4, np.sort(np.concatenate([par[1:-1], par[1:-1][dbl]])), [par[-1]] * 4])
        dn = np.concatenate([[0], np.where(dbl)[0] + 1, [n]]).astype(int)
        d3 = c3.deriv(par[dn])
        tu, tv = surf.deriv(uv[dn, 0], uv[dn, 1])
        M2 = np.zeros((n + 1, 2))
        for i, k in enumerate(dn):                # the pcurve's tangent is the 3D tangent seen in the surface's parameters
            M2[k] = np.linalg.lstsq(np.stack([tu[i], tv[i]], 1), d3[i], rcond=None)[0]
        c2 = Curve(_hermite_solve(par, uv, t2, dn, M2), t2, 3)
        # the curve in the surface must run forward too (measured in space: the two surface
        # parameters have different units)
        Xn = surf(uv[:, 0], uv[:, 1])
        hp = 1e-4 * np.diff(par)
        for fr in (0.02, 0.25, 0.5, 0.75, 0.98):
            tm = par[:-1] + fr * np.diff(par)
            qa, qb = c2(tm - hp), c2(tm + hp)
            adv = ((surf(qb[:, 0], qb[:, 1]) - surf(qa[:, 0], qa[:, 1])) * np.diff(Xn, axis=0)).sum(1)
            if (adv <= 0).any():
                raise FoldError("boundary %r of %r: its curve in the surface runs backwards (interval %d of %d)" % (b.name, surf.name, int(np.argmax(adv <= 0)), n))
        pm = np.concatenate([par[:-1] + f * (par[1:] - par[:-1]) for f in (0.2, 0.5, 0.8)])
        q = c2(pm)
        dev = np.linalg.norm(c3(pm) - surf(q[:, 0], q[:, 1]), axis=1).max()
        par0, par1 = float(par[0]), float(par[-1])
    else:
        X = surf(uv[:, 0], uv[:, 1])
        par = b.params
        if par is None:
            # arc-length parameter. The given nodes may be packed very unevenly (ribs a micron apart
            # next to ribs centimetres apart), which makes a cubic through them overshoot: the edge is
            # re-sampled along the same parameter polyline with a spacing that follows the given one
            # but never grows faster than 30 % per step.
            uv, X = _graded(surf, uv, X)
            par = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
        par = np.asarray(par, float)
        c3 = Curve.interp(X, par)
        c2 = Curve.interp(uv, par)
        pm = np.concatenate([par[:-1] + f * (par[1:] - par[:-1]) for f in (0.2, 0.5, 0.8)])
        q = c2(pm)
        dev = np.linalg.norm(c3(pm) - surf(q[:, 0], q[:, 1]), axis=1).max()
        par0, par1 = float(par[0]), float(par[-1])
    tol = max(3.0 * dev, 1e-7)
    e = BRepBuilderAPI_MakeEdge(c3.occ(), par0, par1).Edge()
    B = BRep_Builder()
    B.UpdateEdge(e, c2.occ(), surf.occ(), TopLoc_Location(), tol)
    B.Range(e, par0, par1)
    B.SameParameter(e, True)
    B.SameRange(e, True)
    ShapeFix_ShapeTolerance().SetTolerance(e, tol, TopAbs_EDGE)
    return e, dev


def make_face(surf: Surf, loops, tol_target=2e-5):
    """Face on surf bounded by loops; each loop is a list of Boundary in order, the outer loop
    first. Loop orientation is arbitrary: the wire is built as given and the face is flipped if
    its area comes out negative. Returns (face, worst deviation of a 3D edge from the surface)."""
    wires, worst = [], 0.0
    for loop in loops:
        mw = BRepBuilderAPI_MakeWire()
        for b in loop:
            e, dev = _edge(surf, b, tol_target)
            worst = max(worst, dev)
            mw.Add(e)
            if not mw.IsDone():
                raise RuntimeError("wire broken at boundary %r of face %r" % (b.name, surf.name))
        w = mw.Wire()
        if not w.Closed():
            raise RuntimeError("open boundary loop on face %r" % surf.name)
        wires.append(w)
    mf = BRepBuilderAPI_MakeFace(surf.occ(), wires[0], True)
    for w in wires[1:]:
        mf.Add(w)
    f = mf.Face()
    from OCP.ShapeFix import ShapeFix_Face
    sf = ShapeFix_Face(f)
    sf.FixOrientation()                         # only wire orientation (outer CCW / holes CW)
    f = sf.Face()
    return f, worst


def face_ok(f):
    return bool(BRepCheck_Analyzer(f, True).IsValid())


def rect_face(surf: Surf, u0=None, u1=None, v0=None, v1=None, tol_target=2e-5):
    """Face on a parameter rectangle (default: the whole surface), with explicit boundaries."""
    a, b, c, d = surf.dom
    u0, u1 = (a if u0 is None else u0), (b if u1 is None else u1)
    v0, v1 = (c if v0 is None else v0), (d if v1 is None else v1)
    loop = [Boundary([[u0, v0], [u1, v0]], line=True, name="v0"), Boundary([[u1, v0], [u1, v1]], line=True, name="u1"),
            Boundary([[u1, v1], [u0, v1]], line=True, name="v1"), Boundary([[u0, v1], [u0, v0]], line=True, name="u0")]
    return make_face(surf, [loop], tol_target)


def why_invalid(f):
    """Short list of what the kernel's checker dislikes about a face."""
    from OCP.TopAbs import TopAbs_WIRE, TopAbs_FACE
    an = BRepCheck_Analyzer(f, True)
    out = set()
    for kind in (TopAbs_FACE, TopAbs_WIRE, TopAbs_EDGE, TopAbs_VERTEX):
        for sub in occ.sub(f, kind):
            r = an.Result(sub)
            if r is None:
                continue
            for getter in ((lambda: r.Status()), (lambda: r.StatusOnShape(f))):
                try:
                    for x in getter():
                        nm = str(x).split(".")[-1]
                        if "NoError" not in nm:
                            out.add(nm)
                except Exception:
                    pass
    return ", ".join(sorted(out)) or "unknown"


def describe_light(shape, lin=1.0, ang=0.3, small_face_mm2=1.0):
    """Facts about a shape without a fine tessellation (the kit's describe() meshes at 0.1 mm,
    which takes very long on a solid several metres long)."""
    free, many = occ.free_edges(shape)
    areas = [occ.area(f) for f in occ.faces_of(shape)]
    return dict(solids=len(occ.solids_of(shape)), faces=len(areas), valid=occ.valid(shape), free_edges=free,
                edges_on_more_than_two_faces=many, max_tolerance_mm=float(occ.tolmax(shape)),
                volume_kernel_mm3=float(occ.volume(shape)), volume_mesh_mm3=float(occ.mesh_volume(shape, lin, ang)),
                area_mm2=float(sum(areas)), faces_under_small_area=int(sum(1 for a in areas if a < small_face_mm2)),
                smallest_face_mm2=float(min(areas)) if areas else None)
