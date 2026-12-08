"""Gates on the STEP file AS READ BACK from disk (never on the shape in memory).

1. structure    schema, units, product, layers, every face named
2. strict read  reader repair off -> valid, declared number of solids, expected face count, tolerance
3. CAD -> model points on the CAD faces evaluated in the field (per face)
4. model -> CAD witness points found on the field along rays that know nothing about the CAD
                layout, exact distance to the B-rep (per zone)

`field` is a function of points (..., 3) in mm returning the field of the finished body in mm,
negative inside: the live oracle, e.g. lambda P: oracle("all", P).

What these gates cannot see: a face that lies on the true surface but overlaps itself. Distances
are zero there. That is caught by the fold checks at build time (brep.fold_count, the forward
check of shared edges) and by the strict read.
"""
import os, time
import numpy as np

import brep
from brep import occ
from solve import bracket_root


def interior_seeds(field, lo, hi, n, seed=1, batch=None, max_batches=60):
    """n points inside the body (field < 0), drawn uniformly in the box lo..hi. For a thin body
    in a large box most draws miss: give a tighter box per region, or your own seed points."""
    rng = np.random.default_rng(seed)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    out, have = [], 0
    batch = batch or max(4 * n, 2000)
    for _ in range(max_batches):
        P = rng.uniform(lo, hi, (batch, 3))
        P = P[field(P) < -1e-6]
        out.append(P)
        have += len(P)
        if have >= n:
            break
    P = np.concatenate(out)[:n]
    if len(P) == 0:
        raise RuntimeError("no interior point found in the box: check the box and the sign of the field")
    return P


def witness_points(field, seeds, reach, seed=1, bias=None, nscan=160):
    """Points on the implicit surface found WITHOUT any knowledge of the CAD layout: a ray leaves
    each interior seed in a random direction and stops at the first sign change of the field.
    reach: how far a ray may go (scalar or per seed, mm); at least the largest thickness.
    bias(seeds, D) -> D may bend the random directions (thin plates are covered more evenly by
    rays that mostly leave across the thickness). Returns (points, index of the seed of each)."""
    rng = np.random.default_rng(seed)
    T = np.asarray(seeds, float)
    D = rng.normal(size=T.shape)
    if bias is not None:
        D = bias(T, D)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    reach = np.broadcast_to(np.asarray(reach, float), (len(T),))
    s = np.linspace(0.0, 1.0, nscan) ** 1.5                     # denser near the seed
    X = reach[:, None] * s
    F = field(T[:, None, :] + X[..., None] * D[:, None, :])
    pos = F > 0
    ok = pos.any(1) & (F[:, 0] < 0)
    i = pos.argmax(1)
    a = np.take_along_axis(X, np.maximum(i - 1, 0)[:, None], 1)[:, 0]
    b = np.take_along_axis(X, i[:, None], 1)[:, 0]
    idx = np.where(ok)[0]
    T, D, a, b = T[ok], D[ok], a[ok], b[ok]
    r = bracket_root(lambda s_: field(T + s_[:, None] * D), a, b, what="witness")
    return T + r[:, None] * D, idx


def face_centres(shape):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    out = []
    for f in occ.faces_of(shape):
        g = GProp_GProps()
        occ.st(BRepGProp, "SurfaceProperties")(f, g)
        c = g.CentreOfMass()
        out.append([c.X(), c.Y(), c.Z(), g.Mass()])
    return np.array(out)


def run(step_path, field, seeds, reach, faces=None, zone_of=None, lin=0.4, ang=0.15, workers=None, save_deviation=True, bias=None, log=print):
    """All four gates. Returns the record (a dict made of plain numbers, ready for json.dump).

    seeds, reach   for the witness points (see interior_seeds, witness_points)
    faces          {name: [x, y, z, area]} from the build (assemble.sew_solid's info["faces"]); the
                   faces read from the file get these names by position, for the per-face table
    zone_of(P)     optional: array of zone labels for points, for the per-zone table
    lin, ang       tessellation used only to place sample points on the CAD faces (mm, rad)
    Call from under `if __name__ == "__main__":` (the exact-distance step starts worker processes)."""
    rep = {"file": os.path.basename(step_path)}
    t0 = time.time()
    # 1 structure ---------------------------------------------------------------------------------
    rep["structure"] = occ.scan(step_path)
    # 2 strict read -------------------------------------------------------------------------------
    sh = occ.read_step(step_path, fix=False)
    d_strict = brep.describe_light(sh)
    d_fix = brep.describe_light(occ.read_step(step_path, fix=True))
    rep["strict_read"] = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in d_strict.items()}
    rep["default_read"] = dict(valid=d_fix["valid"], faces=d_fix["faces"], solids=d_fix["solids"], max_tolerance_mm=float(d_fix["max_tolerance_mm"]))
    log("strict read: valid %s, solids %d, faces %d, free edges %d, largest tolerance %.2e mm" % (
        d_strict["valid"], d_strict["solids"], d_strict["faces"], d_strict["free_edges"], d_strict["max_tolerance_mm"]))
    C = face_centres(sh)
    names = ["face%02d" % i for i in range(len(C))]
    if faces:
        for n, c in faces.items():
            names[int(np.linalg.norm(C[:, :3] - np.array(c[:3]), axis=1).argmin())] = n
    # 3 CAD -> model ------------------------------------------------------------------------------
    P, Tr, fi = occ.tessellate(occ.copy(sh), lin=lin, ang=ang)
    F = field(P)
    a = np.abs(F)
    per = {}
    for i, n in enumerate(names):
        m = fi == i
        if m.any():
            per[n] = dict(points=int(m.sum()), mean_mm=float(a[m].mean()), p99_mm=float(np.quantile(a[m], 0.99)), worst_mm=float(a[m].max()),
                          worst_at=[float(x) for x in P[m][a[m].argmax()]])
    if save_deviation:                       # kept for pictures: points on the CAD faces and the field there
        np.savez_compressed(os.path.splitext(step_path)[0] + ".deviation.npz", P=P.astype(np.float32), T=Tr.astype(np.int32),
                            face=fi.astype(np.int16), F=F.astype(np.float32), names=np.array(names))
    rep["cad_to_model"] = dict(points=int(len(P)), mean_mm=float(a.mean()), p99_mm=float(np.quantile(a, 0.99)), worst_mm=float(a.max()),
                               share_within_0p01=float((a < 0.01).mean()), share_within_0p05=float((a < 0.05).mean()), per_face=per)
    log("CAD -> model: %d points on the faces, mean |field| %.5f, 99 %% %.4f, worst %.4f mm" % (len(P), a.mean(), np.quantile(a, 0.99), a.max()))
    # 4 model -> CAD ------------------------------------------------------------------------------
    W, _ = witness_points(field, seeds, reach, bias=bias)
    workers = workers or max(2, min(12, (os.cpu_count() or 4) - 2))
    dist = occ.distances(sh, W, workers=workers)
    zrep = {}
    if zone_of is not None:
        zone = np.asarray(zone_of(W))
        for z in sorted(set(zone.tolist())):
            m = zone == z
            zrep[str(z)] = dict(points=int(m.sum()), mean_mm=float(dist[m].mean()), p99_mm=float(np.quantile(dist[m], 0.99)), worst_mm=float(dist[m].max()),
                                share_within_0p05=float((dist[m] < 0.05).mean()), worst_at=[float(x) for x in W[m][dist[m].argmax()]])
    rep["model_to_cad"] = dict(points=int(len(W)), mean_mm=float(dist.mean()), p99_mm=float(np.quantile(dist, 0.99)), worst_mm=float(dist.max()),
                               share_within_0p01=float((dist < 0.01).mean()), share_within_0p05=float((dist < 0.05).mean()),
                               worst_at=[float(x) for x in W[dist.argmax()]], per_zone=zrep)
    log("model -> CAD: %d witness points, mean %.5f, 99 %% %.4f, worst %.4f mm (%.1f %% within 0.05)" % (
        len(W), dist.mean(), np.quantile(dist, 0.99), dist.max(), 100 * (dist < 0.05).mean()))
    rep["seconds"] = round(time.time() - t0, 1)
    return rep


def verdict(rep, expected_faces, solids=1, tol_edge=0.01, p99_cad=0.02, worst_cad=0.1, share_005=0.995, worst_model=0.3, min_witness=200):
    """Pass / fail list from a record. The limits are defaults: set them from the contract with the
    receiver, before the build, and write them in the report. Returns (checks, all passed)."""
    s, c, m, st = rep["strict_read"], rep["cad_to_model"], rep["model_to_cad"], rep["structure"]
    checks = [
        ("AP242, one product", bool(st["schema"]) and "AP242" in st["schema"][0] and len(st["products"]) == 1),
        ("every face named (%d of %d)" % (st["named_faces"], st["advanced_faces"]), st["named_faces"] == st["advanced_faces"] == expected_faces),
        ("strict read valid (repair off)", bool(s["valid"])),
        ("%d closed solid(s), no free edge" % solids, s["solids"] == solids and s["free_edges"] == 0 and s["edges_on_more_than_two_faces"] == 0),
        ("face count %d = %d" % (s["faces"], expected_faces), s["faces"] == expected_faces),
        ("same counts with the default reader", rep["default_read"]["faces"] == expected_faces and bool(rep["default_read"]["valid"])),
        ("edge tolerance %.4f <= %.3f mm" % (s["max_tolerance_mm"], tol_edge), s["max_tolerance_mm"] <= tol_edge),
        ("no face under 1 mm2", s["faces_under_small_area"] == 0),
        ("CAD -> model: 99 %% of points within %.3f mm (%.4f)" % (p99_cad, c["p99_mm"]), c["p99_mm"] <= p99_cad),
        ("CAD -> model: worst %.3f <= %.2f mm" % (c["worst_mm"], worst_cad), c["worst_mm"] <= worst_cad),
        ("model -> CAD: %d witness points (>= %d)" % (m["points"], min_witness), m["points"] >= min_witness),
        ("model -> CAD: %.2f %% within 0.05 mm (>= %.1f %%)" % (100 * m["share_within_0p05"], 100 * share_005), m["share_within_0p05"] >= share_005),
        ("model -> CAD: worst %.3f <= %.2f mm" % (m["worst_mm"], worst_model), m["worst_mm"] <= worst_model),
    ]
    return checks, all(ok for _, ok in checks)
