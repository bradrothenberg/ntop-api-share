"""Self-test of the whole route without nTop: an analytic field stands in for the live oracle.

    python selftest.py            # about a minute; exit code 0 = everything behaved as it must

The test body is a bulged bar with a non-circular section and two flat ends. It is built the same
way a real body is: points solved on the field along rays, surfaces fitted and refined, faces with
explicit boundaries (iso lines, a shared seam curve, a plane bounded by a solved curve), mirror,
sew, AP242, gates on the file as read back. Then four planted defects that the checks must catch.
"""
import os, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oracle import AnalyticOracle                                   # noqa: E402
from solve import ray_root                                          # noqa: E402
from brep import Curve, Boundary, make_face, rect_face, plane_surf, face_ok, thin_ribs, rib_surf, fold_count, FoldError   # noqa: E402
import fit, assemble, gates                                         # noqa: E402

LEN, RAD = 120.0, 40.0


def f_skin(P):
    """Zero on the side skin, negative inside. Not a distance, like most implicit fields."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    r2 = y * y + z * z
    lobes = np.where(r2 > 1e-12, (y * y - z * z) / np.maximum(r2, 1e-12), 0.0)
    return np.sqrt(r2) - RAD * (1.0 + 0.25 * np.sin(np.pi * x / LEN)) * (1.0 + 0.15 * lobes)


def f_body(P):
    return np.maximum(f_skin(P), np.maximum(-P[..., 0], P[..., 0] - LEN))


def main():
    ok_all = True

    def check(text, cond):
        nonlocal ok_all
        ok_all &= bool(cond)
        print("%s  %s" % ("ok  " if cond else "FAIL", text), flush=True)

    o = AnalyticOracle({"skin": f_skin, "body": f_body})
    quiet = lambda *a: None

    # ---- 1. points on the field, surfaces fitted and refined -----------------------------------
    def solve(theta, xs):
        T, X = np.meshgrid(theta, xs, indexing="ij")
        c = np.where(np.abs(np.abs(T) - 0.5 * np.pi) < 1e-12, 0.0, np.cos(T))       # the symmetry plane exactly
        O = np.stack([X, 0 * X, 0 * X], -1)
        D = np.stack([0 * X, c, np.sin(T)], -1)
        return ray_root(lambda Q: o("skin", Q), O, D, 0.0, 3 * RAD, nscan=24, want=1, what="skin")[0]
    th0, th1, xm = -0.5 * np.pi, 0.5 * np.pi, 0.5 * LEN
    tol = 0.002
    SA, thA, xA, PA, iA = fit.refine(solve, np.linspace(th0, th1, 17), np.linspace(0.0, xm, 6), lambda P: o("skin", P), tol, "SKIN_A", max_rounds=7, log=quiet)
    SB, thB, xB, PB, iB = fit.refine(solve, np.linspace(th0, th1, 23), np.linspace(xm, LEN, 8), lambda P: o("skin", P), tol, "SKIN_B", max_rounds=7, log=quiet)
    check("surfaces refined to %.3f mm (%.4f, %.4f) on grids %s, %s" % (tol, iA["mid_error_mm"], iB["mid_error_mm"], iA["grid"], iB["grid"]),
          iA["converged"] and iB["converged"])
    lo, up = fit.split_u(SA, 0.0)
    uu, vv = np.linspace(0.05, 1.5, 7), np.linspace(1.0, xm - 1.0, 7)
    check("a surface split by knot insertion is the same surface", np.abs(up(uu, vv) - SA(uu, vv)).max() < 1e-9 and np.abs(lo(-uu, vv) - SA(-uu, vv)).max() < 1e-9)

    # ---- 2. faces with explicit boundaries -----------------------------------------------------
    L = lambda a, b, name="": Boundary([a, b], line=True, name=name)
    faces, dev = {}, {}
    faces["SKIN_A"], dev["SKIN_A"] = rect_face(SA)
    seam = Curve(SA.P[:, -1, :], SA.tu, 3)                       # A's own boundary curve becomes B's edge
    faces["SKIN_B"], dev["SKIN_B"] = make_face(SB, [[Boundary(np.stack([thA, np.full(len(thA), xm)], -1), thA, name="seam", c3=seam),
                                                     L([th1, xm], [th1, LEN]), L([th1, LEN], [th0, LEN]), L([th0, LEN], [th0, xm])]])
    for name, x0, row, th in (("END_0", 0.0, PA[:, 0], thA), ("END_1", LEN, PB[:, -1], thB)):
        Sp = plane_surf([x0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], 2.0 * RAD, name)
        uv = row[:, 1:3]
        faces[name], dev[name] = make_face(Sp, [[Boundary(uv, th, name="rim"), Boundary([uv[-1], uv[0]], line=True, name="sym")]])
    check("4 faces of one side valid on their own, 3D edges within %.1e mm of their surfaces" % max(dev.values()),
          all(face_ok(f) for f in faces.values()) and max(dev.values()) < 5e-3)

    # ---- 3. solid and file -----------------------------------------------------------------------
    named = assemble.mirror_faces(list(faces.items()))
    solid, named2, info = assemble.sew_solid(named, log=quiet)
    check("8 faces sew into one valid solid at %.0e mm" % info["sew"]["tolerance_mm"], info["solid"]["valid"] and info["sew"]["tolerance_mm"] <= 1e-3)
    tmp = tempfile.mkdtemp(prefix="b2c_selftest_")
    step = os.path.join(tmp, "selftest.step")
    layer = lambda n: "SKIN" if n.startswith("SKIN") else "ENDS"
    assemble.write_step(step, solid, named2, layer, {"SKIN": (0.55, 0.66, 0.80), "ENDS": (0.72, 0.74, 0.78)}, product="selftest_body")

    # ---- 4. gates on the file as read back ---------------------------------------------------------
    field = lambda P: o("body", P)
    box = ([0.0, -1.3 * RAD, -1.3 * RAD], [LEN, 1.3 * RAD, 1.3 * RAD])
    seeds = gates.interior_seeds(field, box[0], box[1], 400)
    rep = gates.run(step, field, seeds, reach=LEN + 4 * RAD, faces=info["faces"], workers=1, save_deviation=False, log=quiet)
    checks, ok = gates.verdict(rep, expected_faces=8)
    for t, k in checks:
        if not k:
            print("      gate failed:", t)
    check("all %d gates pass on the file read back (CAD -> model worst %.4f mm, model -> CAD worst %.4f mm)" % (
        len(checks), rep["cad_to_model"]["worst_mm"], rep["model_to_cad"]["worst_mm"]), ok)
    check("the file declares its layers and every face name", set(rep["structure"]["layers"]) >= {"SKIN", "ENDS"} and rep["structure"]["named_faces"] == 8)

    # ---- 5. planted defects ------------------------------------------------------------------------
    # a model that is 0.2 mm bigger than the file
    rep2 = gates.run(step, lambda P: field(P) - 0.2, gates.interior_seeds(lambda P: field(P) - 0.2, box[0], box[1], 400), reach=LEN + 4 * RAD,
                     workers=1, save_deviation=False, log=quiet)
    failed = [t for t, k in gates.verdict(rep2, expected_faces=8)[0] if not k]
    check("defect 1: a model 0.2 mm larger than the file fails the distance gates (%d gates)" % len(failed),
          any("CAD -> model" in t for t in failed) and any("model -> CAD" in t for t in failed))
    # a missing face
    try:
        assemble.sew_solid([nf for nf in named if nf[0] != "END_1_L"], log=quiet)
        check("defect 2: a missing face is reported as an open shell", False)
    except RuntimeError as e:
        check("defect 2: a missing face is reported (%s)" % str(e)[:44], "do not close" in str(e))
    # a wrong face count is caught even when the solid is valid
    check("defect 3: a wrong expected face count fails", not gates.verdict(rep, expected_faces=10)[1])
    # ribs that cross: a surface through all of them folds; thinned, it does not
    n, m, h, Lr = 40, 25, 1.0, 900.0
    ang = np.zeros(n)
    ang[18:23] = -4.0e-3 * np.array([0.4, 0.8, 1.0, 0.8, 0.4])               # the rim normal swings back by 4 mrad: 3.6 mm at the far end
    t = np.linspace(0.0, Lr, m)
    G = np.stack([np.arange(n)[:, None] * h + t[None, :] * np.sin(ang)[:, None], t[None, :] * np.cos(ang)[:, None],
                  0.02 * t[None, :] ** 2 / Lr + 0 * ang[:, None]], -1)
    rho_of = lambda g: np.concatenate([[0.0], np.cumsum(np.maximum(np.linalg.norm(np.diff(g, axis=0), axis=-1).mean(1), 1e-6))])
    s = np.linspace(0.0, 1.0, m)
    try:
        S0, _ = rib_surf(G, rho_of(G), s, "all_ribs")
        folded = sum(fold_count(S0, rho_of(G), s)) > 0
    except FoldError:
        folded = True
    keep, E = thin_ribs(G)
    S1, nfix = rib_surf(G[keep], rho_of(G[keep]), s, "thinned", E)
    check("defect 4: crossing ribs are detected, and %d of %d ribs left out give a patch without folds" % (n - len(keep), n),
          folded and len(keep) < n and fold_count(S1, rho_of(G[keep]), s) == (0, 0))

    print("\nself-test %s (work files in %s)" % ("passed" if ok_all else "FAILED", tmp))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
