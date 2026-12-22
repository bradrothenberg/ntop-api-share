"""Geometry read back from an implicit part by field samples only: the outlines and visible edges for a drawing,
the measurements that check each dimension of a definition against the model, and the volume.

The field is any callable f(points) -> values, for an array of points (n, 3) and an array of n values that are
negative in the material and positive outside (a signed distance, or close to one). Nothing here knows which modelling
kernel made it.

Frame: the part's main axis is Z. The section is the plane y = 0, drawn with the axis horizontal (coordinate a = z)
and x vertical. The end view looks along -Z from the +z end and is drawn as (y, x). Lengths are in the units of the
field (mm for the drawing sheets).

LIPSCHITZ is the largest slope of the field (its change per unit length). It is 1 for an exact signed distance and
for unions and cuts of exact distances. Blends, twisted or scaled fields can be steeper: measure it, or keep the
default. Too small a value lets rays step through thin walls; too large only costs time.
"""
import math
import sys

import numpy as np



# ------------------------------------------------------------------------------------------------ measurements
class Meter:
    """Measures one body. Every value comes from sign changes of the field along a line or a circle."""

    def __init__(self, field):
        self.f = field

    def _cross(self, p0, p1, n=1601):
        """Parameters t in 0..1 where the field changes sign on the segment p0-p1, refined by bisection."""
        p0, p1 = np.array(p0, float), np.array(p1, float)
        t = np.linspace(0.0, 1.0, n)
        inside = self.f(p0 + t[:, None] * (p1 - p0)) < 0
        k = np.nonzero(inside[1:] != inside[:-1])[0]
        lo, hi, lo_in = t[k], t[k + 1], inside[k]
        for _ in range(34 if len(k) else 0):
            mid = 0.5 * (lo + hi)
            same = (self.f(p0 + mid[:, None] * (p1 - p0)) < 0) == lo_in
            lo, hi = np.where(same, mid, lo), np.where(same, hi, mid)
        return [(float(v), not bool(w)) for v, w in zip(0.5 * (lo + hi), lo_in)]      # (t, entering material)

    def radial(self, z, r0, r1, theta=0.0):
        """Radii of the surface crossings between r0 and r1 at height z, on the ray at angle theta (degrees)."""
        c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
        return [r0 + t * (r1 - r0) for t, _ in self._cross((r0 * c, r0 * s, z), (r1 * c, r1 * s, z))]

    def rad(self, z, r0, r1, theta=0.0):
        found = self.radial(z, r0, r1, theta)
        if len(found) != 1:
            raise ValueError(f"{len(found)} surfaces between r {r0} and {r1} at z {z}")
        return found[0]

    def axial(self, r, z0, z1, theta=0.0):
        c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
        return [z0 + t * (z1 - z0) for t, _ in self._cross((r * c, r * s, z0), (r * c, r * s, z1))]

    def ax(self, r, z0, z1, theta=0.0):
        found = self.axial(r, z0, z1, theta)
        if len(found) != 1:
            raise ValueError(f"{len(found)} faces between z {z0} and {z1} at r {r}")
        return found[0]

    def arcs(self, r, z, material=True, n=7200):
        """Angular widths (degrees) of the material (or open) arcs on the circle of radius r at height z."""
        a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
        inside = self.f(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, float(z))], 1)) < 0
        want = inside if material else ~inside
        if want.all() or not want.any():
            return [360.0] if want.all() else []
        start = int(np.nonzero(want & ~np.roll(want, 1))[0][0])
        w = np.roll(want, -start)
        out, run = [], 0
        for v in w:
            if v:
                run += 1
            elif run:
                out.append(run * 360.0 / n)
                run = 0
        if run:
            out.append(run * 360.0 / n)
        return out


# ------------------------------------------------------------------------------------------------ outlines
def _march(v, a0, x0, h):
    """Zero contour of the grid v[i, j] (row i along x, column j along a) as closed polylines of (a, x)."""
    inside = v < 0
    segs = {}

    def edge_point(i0, j0, i1, j1):
        f0, f1 = v[i0, j0], v[i1, j1]
        t = f0 / (f0 - f1)
        return (a0 + (j0 + t * (j1 - j0)) * h, x0 + (i0 + t * (i1 - i0)) * h)

    code = (inside[:-1, :-1] * 1 + inside[:-1, 1:] * 2 + inside[1:, 1:] * 4 + inside[1:, :-1] * 8)
    cells = np.argwhere((code > 0) & (code < 15))
    # edges of a cell: 0 bottom (i, j)-(i, j+1), 1 right (i, j+1)-(i+1, j+1), 2 top (i+1, j+1)-(i+1, j), 3 left (i+1, j)-(i, j)
    table = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 2), (1, 0)], 6: [(0, 2)], 7: [(3, 2)],
             8: [(2, 3)], 9: [(2, 0)], 10: [(0, 3), (2, 1)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    lines = []
    for i, j in cells:
        e = {0: ((i, j), (i, j + 1)), 1: ((i, j + 1), (i + 1, j + 1)), 2: ((i + 1, j + 1), (i + 1, j)),
             3: ((i + 1, j), (i, j))}
        for ea, eb in table[int(code[i, j])]:
            ka = tuple(sorted(e[ea]))
            kb = tuple(sorted(e[eb]))
            lines.append((ka, kb))
    # chain the segments by their grid-edge keys
    nxt = {}
    for ka, kb in lines:
        nxt.setdefault(ka, []).append(kb)
        nxt.setdefault(kb, []).append(ka)
    seen, loops = set(), []
    for start in nxt:
        if start in seen:
            continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            options = [k for k in nxt[cur] if k != prev]
            if not options:
                break
            step = options[0]
            if step == start:
                break
            if step in seen:
                break
            loop.append(step)
            seen.add(step)
            prev, cur = cur, step
        if len(loop) > 3:
            loops.append([edge_point(k[0][0], k[0][1], k[1][0], k[1][1]) for k in loop])
    return loops


def _simplify(points, tol):
    """Douglas-Peucker on a closed polyline."""
    p = np.array(points, float)
    if len(p) < 8:
        return p
    far = int(np.argmax(((p - p[0]) ** 2).sum(1)))

    def rdp(q):
        if len(q) < 3:
            return q
        d = q[-1] - q[0]
        n = math.hypot(d[0], d[1])
        dist = np.abs(d[0] * (q[:, 1] - q[0, 1]) - d[1] * (q[:, 0] - q[0, 0])) / n if n > 1e-12 else np.hypot(*(q - q[0]).T)
        k = int(np.argmax(dist))
        if dist[k] <= tol:
            return np.array([q[0], q[-1]])
        return np.vstack([rdp(q[:k + 1])[:-1], rdp(q[k:])])

    sys.setrecursionlimit(20000)
    a = rdp(p[:far + 1])
    b = rdp(np.vstack([p[far:], p[:1]]))
    return np.vstack([a[:-1], b[:-1]])


def section(field, box, h=None, tol=None):
    """Closed outlines of the cut y = 0, as arrays of (a, x): a along the axis, x across."""
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    size = max(hi[2] - lo[2], hi[0] - lo[0])
    h = h or size / 2600
    tol = tol or 0.32 * h
    m = 4 * h
    a = np.arange(lo[2] - m, hi[2] + m + h, h)
    x = np.arange(lo[0] - m, hi[0] + m + h, h)
    A, Xg = np.meshgrid(a, x)
    v = field(np.stack([Xg.ravel(), np.zeros(Xg.size), A.ravel()], 1)).reshape(Xg.shape)
    # Where two faces of the recipe coincide the field touches zero with no material behind it. A grid line that
    # lands on such a face would give a spike in the outline, so a value of zero counts as outside.
    v = np.where(np.abs(v) < 1e-8 * size, 1e-8 * size, v)
    return [_simplify(l, tol) for l in _march(v, a[0], x[0], h)]


def end_view(field, box, h=None, tol=None, slices=48):
    """Closed outlines of the part seen along its axis: the shadow of the whole part (outside edge and any opening
    that goes right through), as arrays of (y, x)."""
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    h = h or max(hi[1] - lo[1], hi[0] - lo[0]) / 1000
    tol = tol or 0.3 * h
    m = 4 * h
    y = np.arange(lo[1] - m, hi[1] + m + h, h)
    x = np.arange(lo[0] - m, hi[0] + m + h, h)
    Yg, Xg = np.meshgrid(y, x)
    v = np.full(Xg.shape, 1e9)
    for z in np.linspace(lo[2] + 0.002 * (hi[2] - lo[2]), hi[2] - 0.002 * (hi[2] - lo[2]), slices):
        v = np.minimum(v, field(np.stack([Xg.ravel(), Yg.ravel(), np.full(Xg.size, z)], 1)).reshape(Xg.shape))
    return [_simplify(l, tol) for l in _march(v, y[0], x[0], h)]


# ------------------------------------------------------------------------------------------------ visible edges
LIPSCHITZ = 2.6          # see the module text; 2.6 covers a sinusoidal thread on an exact distance (measured 2.25)


def _cast(field, start, d, tmax, h):
    """Rays from `start` (n x 3) along the unit vector d, by sphere tracing. Returns (cls, t): cls 0 = the ray starts
    in the material (a cut face), 1 = it meets a surface at start + t d, 2 = it meets nothing before tmax."""
    n = len(start)
    t = np.zeros(n)
    cls = np.full(n, 2, np.uint8)
    f = field(start)
    cls[f < 0] = 0
    act = np.nonzero(f >= 0)[0]
    tol, smin = h / 20, h / 2
    for _ in range(1500):
        if act.size == 0:
            break
        f = field(start[act] + t[act, None] * d)
        hit = f < tol
        tn = t[act] + np.maximum(f / LIPSCHITZ, smin)
        if hit.any():
            # a surface has material behind it. Where two faces of the recipe coincide the field only touches zero:
            # nothing is there, and the ray goes on. So does a ray that runs along a wall (within 3 degrees of it).
            k = np.nonzero(hit)[0]
            real = field(start[act[k]] + (t[act[k]] + h)[:, None] * d) < -tol
            hit[k[~real]] = False
            tn[k[~real]] = t[act[k[~real]]] + h
        cls[act[hit]] = 1
        t[act] = np.where(hit, t[act], tn)
        act = act[~hit & (tn <= tmax)]
    return cls, t


def _normals(field, p, e):
    g = np.stack([field(p + np.eye(3)[k] * e) - field(p - np.eye(3)[k] * e) for k in range(3)], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)


def _edge_mask(cls, D, N, d, ei, ej, h, crease_deg=14.0):
    """Pixels on a visible edge: the rim of a nearer surface in front of a farther one or of nothing, and creases.
    Pixels beside a cut face are left out: the section outline is drawn there already."""
    from scipy import ndimage
    hit = cls == 1
    nd = N @ d
    nd = np.where(np.abs(nd) < 1e-3, -1e-3, nd)
    slope = {0: np.abs((N @ ei) / nd), 1: np.abs((N @ ej) / nd)}
    near = ndimage.binary_dilation(cls == 0, structure=np.ones((3, 3), bool))
    E = np.zeros(cls.shape, bool)
    cosc = math.cos(math.radians(crease_deg))
    for axis in (0, 1):
        a = (slice(None, -1), slice(None)) if axis == 0 else (slice(None), slice(None, -1))
        b = (slice(1, None), slice(None)) if axis == 0 else (slice(None), slice(1, None))
        ok = ~near[a] & ~near[b]
        both = hit[a] & hit[b] & ok
        dD = D[b] - D[a]
        occ = both & (np.abs(dD) > 3 * h + 2.5 * h * np.minimum(slope[axis][a], slope[axis][b]))
        crease = both & ~occ & ((N[a] * N[b]).sum(-1) < cosc)
        E[a] |= (hit[a] & (cls[b] == 2) & ok) | (occ & (dD > 0)) | crease
        E[b] |= (hit[b] & (cls[a] == 2) & ok) | (occ & (dD <= 0))
    return E


def _thin(img):
    """Zhang-Suen thinning of a boolean image to lines one pixel wide."""
    img = img.copy()
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(img, 1)
            p2, p3, p4, p5 = P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:]
            p6, p7, p8, p9 = P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]
            nb = [p2, p3, p4, p5, p6, p7, p8, p9]
            B = sum(v.astype(np.uint8) for v in nb)
            A = sum((~nb[k] & nb[(k + 1) % 8]).astype(np.uint8) for k in range(8))
            c = (~(p2 & p4 & p6) & ~(p4 & p6 & p8)) if step == 0 else (~(p2 & p4 & p8) & ~(p2 & p6 & p8))
            rm = img & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                img &= ~rm
                changed = True
        if not changed:
            return img


def _trace(sk):
    """Chains of pixels (i, j) along the lines of a thinned image, broken at ends and branch points."""
    pts = [tuple(int(v) for v in p) for p in np.argwhere(sk)]
    have = set(pts)
    nbr = {}
    for i, j in pts:
        out = [(i + di, j + dj) for di, dj in ((0, 1), (1, 0), (0, -1), (-1, 0)) if (i + di, j + dj) in have]
        for di, dj in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            if (i + di, j + dj) in have and (i + di, j) not in have and (i, j + dj) not in have:
                out.append((i + di, j + dj))
        nbr[(i, j)] = out
    used, chains = set(), []

    def walk(p, q):
        chain = [p, q]
        used.add((p, q)), used.add((q, p))
        while len(nbr[q]) == 2:
            r = nbr[q][0] if nbr[q][1] == p else nbr[q][1]
            if (q, r) in used:
                break
            used.add((q, r)), used.add((r, q))
            chain.append(r)
            p, q = q, r
        return chain

    for p in pts:
        if len(nbr[p]) != 2:
            for q in nbr[p]:
                if (p, q) not in used:
                    chains.append(walk(p, q))
    for p in pts:                                           # closed loops with no end and no branch
        if len(nbr[p]) == 2 and (p, nbr[p][0]) not in used:
            chains.append(walk(p, nbr[p][0]))
    return chains


def _rdp(q, tol):
    if len(q) < 3:
        return q
    d = q[-1] - q[0]
    n = math.hypot(d[0], d[1])
    dist = np.abs(d[0] * (q[:, 1] - q[0, 1]) - d[1] * (q[:, 0] - q[0, 0])) / n if n > 1e-12 else np.hypot(*(q - q[0]).T)
    k = int(np.argmax(dist))
    if dist[k] <= tol:
        return np.array([q[0], q[-1]])
    return np.vstack([_rdp(q[:k + 1], tol)[:-1], _rdp(q[k:], tol)])


def _polylines(E, u0, v0, h, min_len):
    """The edge pixels as polylines of (u, v): thinned, traced, smoothed over five pixels and simplified."""
    from scipy import ndimage
    sys.setrecursionlimit(20000)
    out = []
    E = ndimage.binary_closing(np.pad(E, 2), structure=np.ones((3, 3), bool))[2:-2, 2:-2]     # two edges a pixel apart are one line
    for chain in _trace(_thin(E)):
        p = np.array(chain, float)
        closed = len(chain) > 8 and max(abs(chain[0][0] - chain[-1][0]), abs(chain[0][1] - chain[-1][1])) <= 1
        if closed:
            p = np.vstack([p, p[:1]])
            q = np.vstack([p[-3:-1], p, p[1:3]])
            p = np.stack([np.convolve(q[:, k], np.ones(5) / 5, "valid") for k in (0, 1)], 1)
        elif len(p) >= 7:
            core = np.stack([np.convolve(p[:, k], np.ones(5) / 5, "valid") for k in (0, 1)], 1)
            p = np.vstack([p[:1], core, p[-1:]])
        uv = np.stack([u0 + p[:, 1] * h, v0 + p[:, 0] * h], 1)
        if np.hypot(*np.diff(uv, axis=0).T).sum() < min_len:
            continue
        if closed:
            far = int(np.argmax(((uv - uv[0]) ** 2).sum(1)))
            uv = np.vstack([_rdp(uv[:far + 1], 0.45 * h)[:-1], _rdp(uv[far:], 0.45 * h)])
        else:
            uv = _rdp(uv, 0.45 * h)
        out.append(uv)
    return out


def visible_edges(field, box, view="section", pixels=2400, skip=(), skip_r=1e9):
    """Visible edges of the part as polylines, found on a depth picture of the body.

    view "section": the half behind the cut y = 0, seen from the cut; points are (a, x).
    view "end": the whole part seen along the axis from its +z end; points are (y, x). Surfaces inside the radius
    skip_r whose height z is in one of the ranges `skip` give no edges in the end view (a thread seen end-on is only
    noise)."""
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    if view == "section":
        h = max(hi[2] - lo[2], hi[0] - lo[0]) / pixels
        m = 4 * h
        u = np.arange(lo[2] - m, hi[2] + m + h, h)
        v = np.arange(lo[0] - m, hi[0] + m + h, h)
        U, V = np.meshgrid(u, v)
        start = np.stack([V.ravel(), np.zeros(V.size), U.ravel()], 1)
        d, ei, ej, tmax = np.array([0.0, 1.0, 0.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), hi[1] + 20 * h
    else:
        h = max(hi[0] - lo[0], hi[1] - lo[1]) / (pixels * 0.6)
        m = 4 * h
        u = np.arange(lo[1] - m, hi[1] + m + h, h)
        v = np.arange(lo[0] - m, hi[0] + m + h, h)
        U, V = np.meshgrid(u, v)
        z0 = hi[2] + 20 * h
        start = np.stack([V.ravel(), U.ravel(), np.full(V.size, z0)], 1)
        d, ei, ej, tmax = np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), z0 - lo[2] + 20 * h
    cls, t = _cast(field, start, d, tmax, h)
    hit = cls == 1
    N = np.zeros((len(cls), 3))
    N[hit] = _normals(field, start[hit] + t[hit, None] * d, h / 8)
    shape = V.shape
    E = _edge_mask(cls.reshape(shape), np.where(hit, t, 0.0).reshape(shape), N.reshape(shape + (3,)), d, ei, ej, h)
    if view == "end" and skip:
        z = (start[:, 2] - t).reshape(shape)
        inside = (np.hypot(start[:, 0], start[:, 1]) < skip_r).reshape(shape)
        for z0, z1 in skip:
            E &= ~(inside & (z >= z0) & (z <= z1))
    return _polylines(E, u[0], v[0], h, min_len=12 * h)


def _seg_dist(p, a, b):
    """Smallest distance from the point p to the segments a[i] -> b[i]."""
    if not len(a):
        return 1e9
    ab = b - a
    t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0.0, 1.0)
    return float(np.hypot(*(a + t[:, None] * ab - p).T).min())


def tidy_edges(lines, loops, reach=0.3, tol=0.012):
    """Drop the short edge lines that have a loose end. An edge fades out where two surfaces part slowly (the closed
    end coil of a spring against the next coil), and the edge finder then leaves a piece that starts or ends in the
    open. A line stays if it is longer than `reach` times the size of the view, or if each of its ends meets the
    section outline, another edge line or its own other end within `tol` times that size."""
    lines = [np.asarray(l, float) for l in lines]
    pts = np.vstack([np.asarray(l, float) for l in loops] + lines) if (loops or lines) else np.zeros((0, 2))
    if not len(pts):
        return lines
    size = float((pts.max(0) - pts.min(0)).max())
    loop_a = [np.asarray(l, float) for l in loops]
    loop_b = [np.roll(l, -1, 0) for l in loop_a]
    keep = list(range(len(lines)))
    while True:
        drop = None
        for k in keep:
            l = lines[k]
            if np.hypot(*np.diff(l, axis=0).T).sum() > reach * size:
                continue
            a = np.vstack(loop_a + [lines[j][:-1] for j in keep if j != k] or [np.zeros((0, 2))])
            b = np.vstack(loop_b + [lines[j][1:] for j in keep if j != k] or [np.zeros((0, 2))])
            closed = np.hypot(*(l[0] - l[-1])) < tol * size
            if not closed and (_seg_dist(l[0], a, b) > tol * size or _seg_dist(l[-1], a, b) > tol * size):
                drop = k
                break
        if drop is None:
            return [lines[k] for k in keep]
        keep.remove(drop)



def volume(field, box, n=160):
    """Volume of the part, from the share of a regular grid of points in the box that lie in the material. The cells
    at the surface are counted in part, from the field value, so n = 160 is good to about 0.2 % on a turned part."""
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    step = (hi - lo).max() / n
    axes = [np.arange(lo[k] + step / 2, hi[k], step) for k in range(3)]
    total = 0.0
    for z in axes[2]:
        X, Y = np.meshgrid(axes[0], axes[1])
        f = field(np.stack([X.ravel(), Y.ravel(), np.full(X.size, z)], 1))
        total += float(np.clip(0.5 - f / step, 0.0, 1.0).sum())
    return total * step ** 3
