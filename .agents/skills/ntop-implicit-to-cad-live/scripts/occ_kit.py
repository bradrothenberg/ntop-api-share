"""OpenCascade kit for writing a STEP file from an implicit model's own equations (lengths in mm).

Needs: numpy, scipy, cadquery-ocp (imported as OCP). Every tolerance is an argument with a default; nothing here is
geometry of a particular part.

Surfaces      bsurf, interp_surface, eval_surface, face, face_rect, plane_face, cylinder_face
Topology      faces_of, solids_of, compound, copy, sew, free_edges, solid, mirror, transform
No booleans   split (faces against each other), select (keep the pieces the model field says are on the body), close
Exchange      unify, tighten, bounded_pcurves  (run all three after sewing, before writing: see their docstrings)
Measure       valid, tolmax, area, volume (kernel), mesh_volume (trust this one), tessellate, points_in_face, describe
STEP          write_step (AP242, names, layers, colours, header uncertainty), read_step (repair off by default), scan
Distances     distances (exact point to B-rep, parallel)

Each trap this kit guards against was met in practice; the docstrings say which."""
import math
import os
import re
import tempfile
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from OCP.gp import gp_Pnt, gp_Trsf, gp_Ax2, gp_Ax3, gp_Dir, gp_Pln, gp_Cylinder
from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt, Array2_double, List_TopoDS_Shape
from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeFaceMap
from OCP.collections import DataMap_TCollection_AsciiString_TCollection_AsciiString as _StrMap
from OCP.Geom import Geom_BSplineSurface
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Transform,
                                BRepBuilderAPI_Copy)
from OCP.BRepAlgoAPI import BRepAlgoAPI_BuilderAlgo
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GProp import GProp_GProps
from OCP.BRepLib import BRepLib
from OCP.ShapeFix import ShapeFix_Shell, ShapeFix_ShapeTolerance
from OCP.ShapeAnalysis import ShapeAnalysis_ShapeTolerance
from OCP.TopoDS import TopoDS, TopoDS_Shape, TopoDS_Compound
from OCP.TopExp import TopExp_Explorer, TopExp
from OCP.TopAbs import TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID, TopAbs_WIRE, TopAbs_EDGE, TopAbs_VERTEX, TopAbs_REVERSED, TopAbs_IN
from OCP.TopLoc import TopLoc_Location
from OCP.TCollection import TCollection_AsciiString as _S

SEW_TOL = 1e-5          # mm: first sewing tolerance; exact faces from one model close at this
FACE_TOL = 1e-6         # mm
FUZZY = 1e-5            # mm: fuzzy value of the face-splitting algorithm
SEW_LADDER = (1e-5, 1e-4, 1e-3, 5e-3)


def st(o, n):
    """Static method of an OCP class under either of its two spellings (name_s or name)."""
    return getattr(o, n + '_s', None) or getattr(o, n)


# ------------------------------------------------------------------------------------------------ surfaces
def _knots_mults(t):
    u, m = np.unique(np.round(np.asarray(t, float), 9), return_counts=True)
    kn = Array1_double(1, len(u)); mu = Array1_int(1, len(u))
    for i, (a, b) in enumerate(zip(u, m)):
        kn.SetValue(i + 1, float(a)); mu.SetValue(i + 1, int(b))
    return kn, mu


def bsurf(poles, tu, tv, du=3, dv=3, weights=None):
    """Geom_BSplineSurface from poles [nu, nv, 3] and flat knot vectors (scipy convention). This is how a skin is
    written straight from the model: section spline in u, the control points' laws along the loft as splines in v."""
    poles = np.asarray(poles, float)
    nu, nv = poles.shape[:2]
    assert nu == len(tu) - du - 1 and nv == len(tv) - dv - 1, (poles.shape, len(tu), len(tv))
    P = Array2_gp_Pnt(1, nu, 1, nv)
    for i in range(nu):
        for j in range(nv):
            P.SetValue(i + 1, j + 1, gp_Pnt(float(poles[i, j, 0]), float(poles[i, j, 1]), float(poles[i, j, 2])))
    ku, mu = _knots_mults(tu); kv, mv = _knots_mults(tv)
    if weights is None:
        return Geom_BSplineSurface(P, ku, kv, mu, mv, du, dv, False, False)
    W = Array2_double(1, nu, 1, nv)
    for i in range(nu):
        for j in range(nv):
            W.SetValue(i + 1, j + 1, float(weights[i, j]))
    return Geom_BSplineSurface(P, W, ku, kv, mu, mv, du, dv, False, False)


def interp_surface(pts, pu, pv):
    """Bicubic surface through a regular grid of points [nu, nv, 3] at parameters pu [nu], pv [nv].
    Returns the surface, its knot vectors and its poles. Use this for surfaces solved on a field (blend rows, limit
    surfaces) and measure the error between the grid points yourself. The kernel's own point-grid approximation
    (GeomAPI_PointsToBSplineSurface) once returned a surface more than a metre off, and a "valid" face on it."""
    from scipy.interpolate import make_interp_spline
    a = make_interp_spline(np.asarray(pu, float), np.asarray(pts, float), k=3, axis=0)
    b = make_interp_spline(np.asarray(pv, float), a.c, k=3, axis=1)
    poles = np.moveaxis(np.asarray(b.c), 0, 1)
    return bsurf(poles, a.t, b.t, 3, 3), a.t, b.t, poles


def eval_surface(poles, tu, tv, u, v):
    """Points of a bicubic surface (poles [nu, nv, 3], flat knots) at parameters u [n], v [m] -> [n, m, 3]."""
    from scipy.interpolate import BSpline
    Bu = BSpline.design_matrix(np.asarray(u, float), tu, 3).toarray()
    Bv = BSpline.design_matrix(np.asarray(v, float), tv, 3).toarray()
    return np.einsum('ik,jl,kld->ijd', Bu, Bv, poles)


def face(surf, tol=FACE_TOL):
    return BRepBuilderAPI_MakeFace(surf, tol).Face()


def face_rect(surf, u0, u1, v0, v1, tol=FACE_TOL):
    """Face on a parameter rectangle of a surface. Prefer this to cutting the surface itself (Segment) and trimming
    afterwards: a skin cut at stations and then trimmed lost pcurves on its shortened edges when read without repair."""
    return BRepBuilderAPI_MakeFace(surf, float(u0), float(u1), float(v0), float(v1), tol).Face()


def plane_face(point, normal, lo, hi, scale=1.0):
    """A rectangle on a plane, large enough to cut through the box (lo, hi)."""
    n = np.asarray(normal, float); n = n / np.linalg.norm(n)
    c = (np.asarray(lo, float) + np.asarray(hi, float)) / 2
    c = c - ((c - np.asarray(point, float)) @ n) * n
    r = float(np.linalg.norm(np.asarray(hi, float) - np.asarray(lo, float))) * scale
    return BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*[float(x) for x in c]), gp_Dir(*[float(x) for x in n])), -r, r, -r, r).Face()


def cylinder_face(point, direction, radius, lo, hi, scale=1.0):
    """The wall of a cylinder about an axis, long enough to pass through the box (lo, hi)."""
    d = np.asarray(direction, float); d = d / np.linalg.norm(d)
    c = (np.asarray(lo, float) + np.asarray(hi, float)) / 2
    p = np.asarray(point, float); p = p + ((c - p) @ d) * d
    r = float(np.linalg.norm(np.asarray(hi, float) - np.asarray(lo, float))) * scale
    ref = np.cross(d, [1.0, 0.0, 0.0])
    if np.linalg.norm(ref) < 1e-6:
        ref = np.cross(d, [0.0, 0.0, 1.0])
    ax = gp_Ax3(gp_Pnt(*[float(x) for x in p - r * d]), gp_Dir(*[float(x) for x in d]), gp_Dir(*[float(x) for x in ref]))
    return BRepBuilderAPI_MakeFace(gp_Cylinder(ax, float(radius)), 0.0, 2 * np.pi, 0.0, 2 * r).Face()


# ------------------------------------------------------------------------------------------------ topology
_CAST = {TopAbs_SHELL: 'Shell', TopAbs_SOLID: 'Solid', TopAbs_WIRE: 'Wire', TopAbs_EDGE: 'Edge', TopAbs_FACE: 'Face', TopAbs_VERTEX: 'Vertex'}


def sub(shape, kind):
    out = []; ex = TopExp_Explorer(shape, kind)
    while ex.More():
        out.append(st(TopoDS, _CAST[kind])(ex.Current())); ex.Next()
    return out


def faces_of(shape):
    return sub(shape, TopAbs_FACE)


def solids_of(shape):
    return sub(shape, TopAbs_SOLID)


def compound(shapes):
    c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def copy(shape):
    return BRepBuilderAPI_Copy(shape, True, False).Shape()


def sew(shapes, tol=SEW_TOL):
    s = BRepBuilderAPI_Sewing(tol)
    for x in shapes:
        s.Add(x)
    s.Perform()
    return s.SewedShape()


def free_edges(shape):
    """(edges on one face only, seams excluded; edges on more than two faces). Both must be 0 for a closed solid."""
    m = EdgeFaceMap(); st(TopExp, 'MapShapesAndAncestors')(shape, TopAbs_EDGE, TopAbs_FACE, m)
    free = many = 0
    for i in range(1, m.Extent() + 1):
        e = st(TopoDS, 'Edge')(m.FindKey(i))
        if st(BRep_Tool, 'Degenerated')(e):
            continue
        fl = [f for f in m.FindFromIndex(i)]
        if len(fl) == 1 and not st(BRep_Tool, 'IsClosed')(e, st(TopoDS, 'Face')(fl[0])):
            free += 1
        elif len(fl) > 2:
            many += 1
    return free, many


def solid(shape):
    """Sewn closed shell(s) -> one solid with outward orientation."""
    shells = sub(shape, TopAbs_SHELL)
    assert len(shells) >= 1, 'no shell'
    ms = BRepBuilderAPI_MakeSolid()
    for sh in shells:
        f = ShapeFix_Shell(sh); f.Perform(); ms.Add(st(TopoDS, 'Shell')(f.Shell()))
    so = ms.Solid()
    st(BRepLib, 'OrientClosedSolid')(so)
    return so


def mirror(shape, point=(0, 0, 0), normal=(0, 1, 0)):
    """Mirror image in a plane. Build one half and mirror it: both sides are then identical by construction."""
    t = gp_Trsf(); t.SetMirror(gp_Ax2(gp_Pnt(*[float(x) for x in point]), gp_Dir(*[float(x) for x in normal])))
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def transform(shape, M):
    """Rigid transform by a 4 x 4 matrix (rotation and translation). Surfaces keep their kind, so a body that only
    moves with a parameter (a hinge, a pivot, a slide) is fitted once and then moved exactly."""
    t = gp_Trsf(); t.SetValues(*[float(M[i][j]) for i in range(3) for j in range(4)])
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


# ------------------------------------------------------------------------------------------------ solids without booleans
def split(named, fuzzy=FUZZY):
    """Mutual split of faces. named: list of (name, face). Returns pieces as (name, face, index of the source face).
    The kernel only intersects faces here; it never decides what is inside. Its boolean operations were seen to fail
    silently on free-form bodies (an intersection returning nothing, a cut leaving a piece uncut, a body vanishing at
    one end of a parameter range while the result stayed "valid")."""
    algo = BRepAlgoAPI_BuilderAlgo()
    lst = List_TopoDS_Shape()
    for _, f in named:
        lst.Append(f)
    algo.SetArguments(lst); algo.SetFuzzyValue(fuzzy); algo.SetRunParallel(True); algo.SetNonDestructive(True)
    algo.Build()
    if not algo.IsDone():
        raise RuntimeError('the kernel could not split the faces against each other')
    out = []
    for i, (name, f) in enumerate(named):
        if algo.IsDeleted(f):
            continue
        mod = [st(TopoDS, 'Face')(x) for x in algo.Modified(f) if x.ShapeType() == TopAbs_FACE]
        for g in (mod if mod else [f]):
            if any(g.IsSame(h) for _, h, _ in out):       # two sources on one surface give one piece: listed once
                continue
            out.append((name, g, i))
    return out


def _outline_points(f):
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    pts = []
    for e in sub(f, TopAbs_EDGE):
        if st(BRep_Tool, 'Degenerated')(e):
            continue
        c = BRepAdaptor_Curve(e)
        q = c.Value((c.FirstParameter() + c.LastParameter()) / 2)
        pts.append([q.X(), q.Y(), q.Z()])
    if not pts:
        return np.zeros((0, 3))
    P = np.array(pts)
    return np.vstack([P, P.mean(0)])


def select(pieces, field, tol=0.003, source_tol=None, samples=7, fit_factor=4.0):
    """Keep the pieces that lie on the body: field(points [n, 3] in mm) -> values in mm, zero on the body's surface.
    A piece buried in another body or hanging outside has a non-zero field and is dropped. tol is the band; per source
    face it is widened to fit_factor times that face's own measured fit error (source_tol, list by source index), so
    a fitted face is not rejected and a sliver thinner than a wide band is not kept. The median of the samples decides.
    Returns the kept pieces and one table row per piece (print the table: it is the record of what was dropped)."""
    pts = [points_in_face(f, samples) for _, f, _ in pieces]
    allp = np.concatenate([p for p in pts if len(p)] or [np.zeros((0, 3))])
    val = np.asarray(field(allp), float) if len(allp) else np.zeros(0)
    kept, rows = [], []
    a = 0
    for (name, f, src), p in zip(pieces, pts):
        v = val[a:a + len(p)]; a += len(p)
        t = max(tol, fit_factor * source_tol[src]) if source_tol is not None else tol
        if len(p) == 0:                                    # a sliver with no interior point: judged on its outline
            q = _outline_points(f)
            w = np.abs(np.asarray(field(q), float)) if len(q) else np.array([np.inf])
            keep = bool(len(q) >= 3 and w.max() < t)
            rows.append(dict(name=name, source=src, area_mm2=area(f), samples=0, field_worst_mm=float(w.max()), kept=keep, sliver=True))
        else:
            med = float(np.median(v)); keep = abs(med) < t
            rows.append(dict(name=name, source=src, area_mm2=area(f), samples=int(len(p)), field_median_mm=med,
                             field_worst_mm=float(np.abs(v).max()), kept=bool(keep), partly_off=bool(keep and np.abs(v).max() >= t)))
        if keep:
            kept.append((name, f, src))
    return kept, rows


def close(faces, ladder=SEW_LADDER):
    """Sew at the tightest tolerance of the ladder that leaves no free edge. Returns (shape, tolerance, free, many).
    Never widen the ladder until a wrong shape closes: free edges at 0.005 mm mean a face is missing or misplaced."""
    last = None
    for tol in ladder:
        sh = sew(faces, tol)
        free, many = free_edges(sh)
        last = (sh, tol, free, many)
        if free == 0:
            break
    return last


# ------------------------------------------------------------------------------------------------ exchange
def unify(shape, linear=1e-6, angular=1e-6):
    """Merge neighbouring faces that lie on one and the same surface. Also needed for exchange: an edge between two
    faces of one surface is written with two pcurves on that surface, and a reader without repair attaches neither."""
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    u = ShapeUpgrade_UnifySameDomain(shape, True, True, False)
    u.SetLinearTolerance(linear); u.SetAngularTolerance(angular)
    u.Build()
    return u.Shape()


def tighten(shape, tol=1e-6):
    """Reset edge and vertex tolerances and let the kernel recompute what each edge needs. Sewing leaves tolerances at
    the sewing value; this brings them down to the real gap. Returns the input unchanged if the result is not valid."""
    cp = copy(shape)
    ShapeFix_ShapeTolerance().SetTolerance(cp, tol, TopAbs_EDGE)
    ShapeFix_ShapeTolerance().SetTolerance(cp, tol, TopAbs_VERTEX)
    st(BRepLib, 'SameParameter')(cp, tol, True)
    st(BRepLib, 'UpdateTolerances')(cp, True)
    return cp if valid(cp) else shape


def bounded_pcurves(shape):
    """Replace every unbounded 2D line that serves as a pcurve by a bounded B-spline on the edge's range. Returns the
    copy and the number replaced. Reason: a STEP reader with repair off dropped the line pcurve of a shortened
    iso-parametric edge, which left a face invalid; with bounded curves the same file reads valid. A file that is only
    valid after the reader's repair arrives in other systems as loose faces."""
    from OCP.Geom2d import Geom2d_TrimmedCurve, Geom2d_Line
    from OCP.Geom2dConvert import Geom2dConvert
    from OCP.Convert import Convert_TgtThetaOver2
    cp = copy(shape); B = BRep_Builder(); n = 0
    for f in faces_of(cp):
        for e in sub(f, TopAbs_EDGE):
            if st(BRep_Tool, 'Degenerated')(e):
                continue
            a0, a1 = st(BRep_Tool, 'Range')(e)
            pc = st(BRep_Tool, 'CurveOnSurface')(e, f, 0.0, 0.0)
            if pc is None:
                continue
            basis = pc.BasisCurve() if isinstance(pc, Geom2d_TrimmedCurve) else pc
            if isinstance(basis, Geom2d_Line):
                bs = st(Geom2dConvert, 'CurveToBSplineCurve')(Geom2d_TrimmedCurve(basis, a0, a1), Convert_TgtThetaOver2)
                B.UpdateEdge(e, bs, f, st(BRep_Tool, 'Tolerance')(e)); n += 1
    return cp, n


def for_exchange(shape):
    """The three steps to run on a sewn solid before it is written: unify, tighten, bounded_pcurves."""
    s = tighten(unify(shape))
    s, n = bounded_pcurves(s)
    return s


# ------------------------------------------------------------------------------------------------ measure
def valid(shape):
    return bool(BRepCheck_Analyzer(shape, True).IsValid())


def tolmax(shape):
    """Largest edge and vertex tolerance stored in the shape (mm)."""
    a = ShapeAnalysis_ShapeTolerance()
    return max(a.Tolerance(shape, 1, TopAbs_EDGE), a.Tolerance(shape, 1, TopAbs_VERTEX))


def volume(shape):
    """The kernel's volume integral. Do not trust it alone on long trimmed spline faces: it once returned about a
    quarter of a body's true volume, on a valid closed solid. Compare with mesh_volume."""
    g = GProp_GProps(); st(BRepGProp, 'VolumeProperties')(shape, g); return g.Mass()


def area(shape):
    g = GProp_GProps(); st(BRepGProp, 'SurfaceProperties')(shape, g); return g.Mass()


def tessellate(shape, lin=0.1, ang=0.2):
    """Triangles of a shape: points [n, 3], triangles [m, 3], face index per point. A coarse screen only: a
    tessellation asked for 0.02 mm was up to 0.6 mm off on long narrow spline faces."""
    BRepMesh_IncrementalMesh(shape, lin, False, ang, True)
    P, T, F = [], [], []
    base = 0
    for i, f in enumerate(faces_of(shape)):
        loc = TopLoc_Location(); tr = st(BRep_Tool, 'Triangulation')(f, loc)
        if tr is None or tr.NbTriangles() == 0:
            continue
        n = tr.NbNodes()
        P.append(np.array([[p.X(), p.Y(), p.Z()] for p in (tr.Node(k) for k in range(1, n + 1))]))
        T.append(np.array([tr.Triangle(k).Get() for k in range(1, tr.NbTriangles() + 1)]) - 1 + base)
        F.append(np.full(n, i)); base += n
    if not P:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int)
    return np.vstack(P), np.vstack(T), np.concatenate(F)


def mesh_volume(shape, lin=0.1, ang=0.2):
    """Volume from a tessellation of the faces, signed by face orientation."""
    vol = 0.0
    for f in faces_of(copy(shape)):
        P, T, _ = tessellate(f, lin, ang)
        if len(T) == 0:
            continue
        if f.Orientation() == TopAbs_REVERSED:
            T = T[:, ::-1]
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        vol += float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6)
    return vol


def points_in_face(f, n, lin=0.5, ang=0.5, refinements=3):
    """Up to n points inside the face and on its surface, those farthest from its boundary first. Triangle centroids
    are put back on the surface and tested against the face's own boundary: on a thin face a centroid can fall outside
    the face (a "sample" a tenth of a millimetre outside once produced a false failure of over a millimetre)."""
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.gp import gp_Pnt2d
    from scipy.spatial import cKDTree
    surf = st(BRep_Tool, 'Surface')(f)
    for _ in range(refinements):
        P, T, _f = tessellate(copy(f), lin, ang)
        if len(T):
            cen = P[T].mean(1)
            e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
            ue, cnt = np.unique(e, axis=0, return_counts=True)
            bnd = np.unique(ue[cnt == 1])
            if len(bnd):
                d, _i = cKDTree(P[bnd]).query(cen)
                cen = cen[np.argsort(-d)]
            out = []
            for c in cen[:4 * n]:
                pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(*[float(x) for x in c]), surf)
                if not pr.NbPoints():
                    continue
                u, v = pr.LowerDistanceParameters()
                if BRepClass_FaceClassifier(f, gp_Pnt2d(u, v), FACE_TOL).State() == TopAbs_IN:
                    q = pr.NearestPoint(); out.append([q.X(), q.Y(), q.Z()])
                    if len(out) >= n:
                        break
            if out:
                return np.array(out)
        lin = lin / 4.0
    return np.zeros((0, 3))


def describe(shape, small_face_mm2=1.0):
    free, many = free_edges(shape)
    areas = [area(f) for f in faces_of(shape)]
    return dict(solids=len(solids_of(shape)), shells=len(sub(shape, TopAbs_SHELL)), faces=len(areas), valid=valid(shape),
                free_edges=free, edges_on_more_than_two_faces=many, max_tolerance_mm=tolmax(shape),
                volume_mesh_mm3=mesh_volume(shape), volume_kernel_mm3=volume(shape), area_mm2=float(sum(areas)),
                faces_under_small_area=int(sum(1 for a in areas if a < small_face_mm2)), smallest_face_mm2=float(min(areas)) if areas else None)


# ------------------------------------------------------------------------------------------------ STEP
def declared_uncertainty(tol, step=0.0005):
    """Header uncertainty for a measured largest tolerance: rounded up to the next step."""
    return max(step, math.ceil(tol / step - 1e-9) * step)


def write_step(path, product, items, uncertainty_mm, schema='AP242DIS', unit='MM', author='', origin=''):
    """One product. items: list of dict(name, layer, colour=(r, g, b) sRGB 0..1, shape, faces=[(face, name, layer, colour), ...]).
    Each item is a named shape on a layer with a colour; each listed face gets its own name (ADVANCED_FACE), layer and
    colour. uncertainty_mm goes in the header: give the largest tolerance measured on the shape as read back
    (declared_uncertainty), not a wish. Returns (transfer ok, write status)."""
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.TCollection import TCollection_ExtendedString, TCollection_HAsciiString
    from OCP.Interface import Interface_Static
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.APIHeaderSection import APIHeaderSection_MakeHeader
    path = str(path)
    comp = compound([it['shape'] for it in items])
    app = st(XCAFApp_Application, 'GetApplication')()
    doc = TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    app.NewDocument(TCollection_ExtendedString('MDTV-XCAF'), doc)
    stool = st(XCAFDoc_DocumentTool, 'ShapeTool')(doc.Main()); ltool = st(XCAFDoc_DocumentTool, 'LayerTool')(doc.Main())
    ctool = st(XCAFDoc_DocumentTool, 'ColorTool')(doc.Main())
    top = stool.AddShape(comp, False)
    st(TDataStd_Name, 'Set')(top, TCollection_ExtendedString(product))

    def tag(shape, name, layer, colour):
        lab = TDF_Label()
        stool.AddSubShape(top, shape, lab)
        if lab.IsNull():
            return False
        if name:
            st(TDataStd_Name, 'Set')(lab, TCollection_ExtendedString(name))
        if layer is not None:
            ltool.SetLayer(lab, TCollection_ExtendedString(str(layer)))
        if colour is not None:
            r, g, b = colour                               # sRGB: the linear default writes visibly darker colours
            ctool.SetColor(lab, Quantity_Color(float(r), float(g), float(b), Quantity_TOC_sRGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        return True

    for it in items:
        tag(it['shape'], it.get('name'), it.get('layer'), it.get('colour'))
        for fc in it.get('faces', []):
            f, name, layer = fc[0], fc[1], fc[2]
            tag(f, name, layer, fc[3] if len(fc) > 3 else it.get('colour'))
    w = STEPCAFControl_Writer()
    # the static settings are read when the transfer starts, and the schema only takes after the writer exists:
    # set before the writer is created, the file comes out AP214
    st(Interface_Static, 'SetCVal')('write.step.schema', schema)
    st(Interface_Static, 'SetCVal')('write.step.unit', unit)
    st(Interface_Static, 'SetIVal')('write.stepcaf.subshapes.name', 1)
    st(Interface_Static, 'SetIVal')('write.precision.mode', 2)                 # 2 = the value given below
    st(Interface_Static, 'SetRVal')('write.precision.val', float(uncertainty_mm))
    w.SetColorMode(True); w.SetLayerMode(True); w.SetNameMode(True)
    ok = w.Transfer(doc, STEPControl_AsIs)
    hdr = APIHeaderSection_MakeHeader(w.ChangeWriter().Model())
    hdr.SetName(TCollection_HAsciiString(os.path.basename(path)))
    if author:
        hdr.SetAuthorValue(1, TCollection_HAsciiString(author)); hdr.SetOrganizationValue(1, TCollection_HAsciiString(author))
    if origin:
        hdr.SetOriginatingSystem(TCollection_HAsciiString(origin))
    status = w.Write(path)
    return bool(ok), status


# every FixShape mode the STEP reader fills in by default (-1 = fix when needed). 0 forbids the fix.
FIX_MODES = """FixFreeShellMode FixFreeFaceMode FixFreeWireMode FixSameParameterMode FixSolidMode
FixShellOrientationMode CreateOpenSolidMode FixShellMode FixFaceOrientationMode FixFaceMode FixWireMode
FixOrientationMode FixAddNaturalBoundMode FixMissingSeamMode FixSmallAreaWireMode RemoveSmallAreaFaceMode
FixIntersectingWiresMode FixLoopWiresMode FixSplitFaceMode AutoCorrectPrecisionMode ModifyTopologyMode
ModifyGeometryMode ClosedWireMode PreferencePCurveMode FixReorderMode FixSmallMode FixConnectedMode
FixEdgeCurvesMode FixDegeneratedMode FixLackingMode FixSelfIntersectionMode RemoveLoopMode FixReversed2dMode
FixRemovePCurveMode FixRemoveCurve3dMode FixAddPCurveMode FixAddCurve3dMode FixSeamMode FixShiftedMode
FixEdgeSameParameterMode FixNotchedEdgesMode FixTailMode FixSelfIntersectingEdgeMode FixIntersectingEdgesMode
FixNonAdjacentIntersectingEdgesMode FixVertexPositionMode FixVertexToleranceMode""".split()


def read_step(path, fix=False):
    """The shape of a STEP file. fix=False: every repair mode of the reader off, so the result is what the file says.
    fix=True: the default reader. A file must be valid both ways. The repair switch must be set AFTER ReadFile and
    BEFORE TransferRoots: ReadFile resets the parameters, so a map set earlier is silently lost. Raises if the reader
    did not keep the setting (older kernels have no such switch: then say the strict read was not possible)."""
    from OCP.STEPControl import STEPControl_Reader
    r = STEPControl_Reader()
    if r.ReadFile(str(path)) != 1:
        raise IOError('cannot read ' + str(path))
    if not fix:
        m = _StrMap()
        for k in FIX_MODES:
            m.Bind(_S('FixShape.' + k), _S('0'))
        for k, v in (('Tolerance3d', '1e-06'), ('MaxTolerance3d', '1'), ('MinTolerance3d', '1e-07')):
            m.Bind(_S('FixShape.' + k), _S(v))
        r.SetShapeFixParameters(m)
    r.TransferRoots()
    if not fix:
        g = r.GetShapeFixParameters()
        kept = all(g.IsBound(_S('FixShape.' + k)) and g.Find(_S('FixShape.' + k)).ToCString() == '0'
                   for k in ('FixShellMode', 'FixFaceMode', 'FixWireMode', 'FixSolidMode', 'FixSameParameterMode'))
        if not kept:
            raise RuntimeError('the reader did not keep the repair-off setting')
    return r.OneShape()


def scan(path):
    """Facts read from the file text, no kernel: schema, units, products, layers, entity counts, face names, uncertainty."""
    txt = open(str(path), 'r', encoding='utf-8', errors='ignore').read()
    names = re.findall(r"ADVANCED_FACE\('([^']*)'", txt)
    return dict(schema=re.findall(r"FILE_SCHEMA\s*\(\(\s*'([^']*)'", txt),
                products=sorted(set(re.findall(r"=\s*PRODUCT\('([^']*)'", txt))),
                units=sorted(set(re.findall(r"SI_UNIT\(([^)]*)\)", txt))),
                layers=sorted(set(re.findall(r"PRESENTATION_LAYER_ASSIGNMENT\('([^']*)'", txt))),
                uncertainty=sorted(set(float(x) for x in re.findall(r"UNCERTAINTY_MEASURE_WITH_UNIT\(LENGTH_MEASURE\(([-0-9.eE+]+)\)", txt))),
                advanced_faces=len(names), named_faces=sum(1 for n in names if n),
                manifold_solid_brep=len(re.findall(r"MANIFOLD_SOLID_BREP\(", txt)),
                open_shells=len(re.findall(r"OPEN_SHELL\(", txt)), closed_shells=len(re.findall(r"CLOSED_SHELL\(", txt)),
                colours=len(set(re.findall(r"COLOUR_RGB\('[^']*',([^)]*)\)", txt))), size_mb=os.path.getsize(str(path)) / 1e6)


def write_brep(shape, path):
    st(BRepTools, 'Write')(shape, str(path))


def read_brep(path):
    s = TopoDS_Shape(); st(BRepTools, 'Read')(s, str(path), BRep_Builder()); return s


# ------------------------------------------------------------------------------------------------ exact distances
_D = {}


def _dist_init(path):
    _D['shape'] = read_brep(path)


def _dist_job(P):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    out = np.full(len(P), np.nan)
    for i, p in enumerate(P):
        ex = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(float(p[0]), float(p[1]), float(p[2]))).Vertex(), _D['shape'])
        if ex.IsDone():
            out[i] = ex.Value()
    return out


def distances(shape, P, workers=8):
    """Exact distance of each point [n, 3] to the nearest face of the shape (point to trimmed surface, not to a
    tessellation). Use it for every claim under 0.1 mm. About 3 minutes for 18,000 points on 48 processes against a
    solid of a few hundred spline faces. Call from under `if __name__ == '__main__':` (the pool is spawned)."""
    P = np.asarray(P, float).reshape(-1, 3)
    if len(P) == 0:
        return np.zeros(0)
    tmp = None
    if not isinstance(shape, (str, Path)):
        tmp = tempfile.NamedTemporaryFile(suffix='.brep', delete=False); tmp.close()
        write_brep(compound(faces_of(shape)), tmp.name); path = tmp.name
    else:
        path = str(shape)
    try:
        if workers <= 1 or len(P) < 4 * workers:
            _dist_init(path); return _dist_job(P)
        with get_context('spawn').Pool(workers, initializer=_dist_init, initargs=(path,)) as pool:
            return np.concatenate(pool.map(_dist_job, np.array_split(P, workers * workers)))
    finally:
        if tmp is not None:
            Path(tmp.name).unlink(missing_ok=True)
