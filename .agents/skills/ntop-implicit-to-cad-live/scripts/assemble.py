"""From named faces to a closed solid and an AP242 STEP file.

mirror_faces   faces of one side -> both sides, names with a suffix
sew_solid      sew at the smallest tolerance that closes, make one solid, bring tolerances down to
               the real gaps, and give every face its name back
write_step     AP242, millimetres, one product, every face named, on a layer, with a colour
"""
import os
import numpy as np

from brep import occ, describe_light

SEW_LADDER = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 2e-2)      # mm


def mirror_faces(named, point=(0.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0), suffix=("_R", "_L")):
    """named: [(name, face)] of one side. Returns both sides, the given side first."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf, gp_Ax2, gp_Pnt, gp_Dir
    from OCP.TopoDS import TopoDS
    tr = gp_Trsf()
    tr.SetMirror(gp_Ax2(gp_Pnt(*[float(x) for x in point]), gp_Dir(*[float(x) for x in normal])))
    out = [(n + suffix[0], f) for n, f in named]
    out += [(n + suffix[1], occ.st(TopoDS, "Face")(BRepBuilderAPI_Transform(f, tr, True).Shape())) for n, f in named]
    return out


def _centre_area(f):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    g = GProp_GProps()
    occ.st(BRepGProp, "SurfaceProperties")(f, g)
    c = g.CentreOfMass()
    return np.array([c.X(), c.Y(), c.Z(), g.Mass()])


def sew_solid(named, ladder=SEW_LADDER, solids=1, log=print):
    """named: [(name, face)], all faces of the body. Returns (solid, [(name, face in the solid)], info).

    The faces are sewn at the first tolerance of the ladder that leaves no free edge and no edge on
    more than two faces. Faces whose shared boundaries are the same curve close at the first steps;
    needing the last ones means a face is missing or misplaced, so the ladder ends where a wrong
    shape could start to close. Raises if the faces do not close, if the result is not one valid
    solid with as many faces as were given, or if a face cannot be found again."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing
    result = None
    for tol in ladder:
        sw = BRepBuilderAPI_Sewing(tol)
        for _, f in named:
            sw.Add(f)
        sw.Perform()
        sh = sw.SewedShape()
        free, many = occ.free_edges(sh)
        result = (sh, tol, free, many)
        if free == 0 and many == 0:
            break
    sh, tol, free, many = result
    info = dict(sew=dict(tolerance_mm=tol, free_edges=free, edges_on_more_than_two_faces=many))
    log("sewn at %.0e mm: %d free edges, %d edges on more than two faces" % (tol, free, many))
    if free or many:
        raise RuntimeError("the faces do not close: %d free edges, %d over-shared at %.0e mm" % (free, many, tol))
    so = occ.solid(sh)
    so = occ.tighten(so)
    so, _ = occ.bounded_pcurves(so)
    # names follow the faces by position: same centre of area, same area
    out_faces = occ.faces_of(so)
    C = np.array([_centre_area(f) for f in out_faces])
    size = float(np.ptp(C[:, :3], axis=0).max()) or 1.0
    named2, used = [], set()
    for n, f in named:
        c0 = _centre_area(f)
        dist = np.linalg.norm(C[:, :3] - c0[:3], axis=1)
        i = int(dist.argmin())
        if dist[i] > 1e-4 * size + 10 * tol or abs(C[i, 3] - c0[3]) > 2e-3 * max(c0[3], 1.0) or i in used:
            raise RuntimeError("face %s cannot be found in the sewn solid" % n)
        used.add(i)
        named2.append((n, out_faces[i]))
    desc = describe_light(so)
    info["solid"] = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in desc.items()}
    info["faces"] = {n: [float(x) for x in _centre_area(f)] for n, f in named2}
    log("solid: valid %s, %d faces, largest tolerance %.2e mm" % (desc["valid"], desc["faces"], desc["max_tolerance_mm"]))
    if not desc["valid"] or desc["faces"] != len(named) or desc["solids"] != solids:
        raise RuntimeError("solid check failed: %s" % desc)
    return so, named2, info


def write_step(path, solid, named, layer_of, colours, product="part", author="", origin="nTop implicit, surfaces solved on the field"):
    """named: [(name, face in the solid)]; layer_of(name) -> layer; colours: {layer: (r, g, b)} sRGB 0..1.
    The header carries the largest tolerance measured on the solid, rounded up. Returns facts for the record."""
    tol = occ.tolmax(solid)
    unc = occ.declared_uncertainty(tol)
    item = dict(name=product, layer=None, colour=None, shape=solid,
                faces=[(f, n, layer_of(n), colours.get(layer_of(n))) for n, f in named])
    ok, status = occ.write_step(path, product, [item], unc, author=author, origin=origin)
    if not ok or not os.path.exists(path):
        raise RuntimeError("the STEP file was not written (%s)" % status)
    return dict(path=os.path.basename(path), declared_uncertainty_mm=unc, size_mb=round(os.path.getsize(path) / 1e6, 2))
