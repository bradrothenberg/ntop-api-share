"""Worked example: a flanged bushing with its model-based definition and drawing sheet.

It needs numpy and scipy only. The part is a plain numpy field, so this runs without any modelling kernel; with ORCA
or another kernel, pass that kernel's sampling function as Part.field instead.

    python flanged_bushing.py [out folder]          default: ./mbd_example/out, with ./mbd_example/definitions beside it

All sizes, tolerances and the material are example values.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mbd_define as md
import mbd_drawing
from mbd_define import Part, basic, gdt, general_profile, mass, note, size, tex

# ------------------------------------------------------------------------------------------------ the model
D_BORE, D_BODY, D_FLANGE = 12.0, 20.0, 32.0
L, T_FLANGE = 30.0, 5.0
D_CBORE, CBORE = 15.0, 4.0
GROOVE_D, GROOVE_Z0, GROOVE_W = 18.0, 22.0, 2.0
HOLE_D, HOLE_PCD, N_HOLES = 4.5, 26.0, 4


def field(p):
    """Negative in the material. Frame: axis Z, z = 0 at the flange face (datum B), the body towards +z."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    r = np.hypot(x, y)
    cyl = lambda rad, z0, z1: np.maximum(r - rad, np.maximum(z0 - z, z - z1))
    f = np.minimum(cyl(D_BODY / 2, 0.0, L), cyl(D_FLANGE / 2, 0.0, T_FLANGE))
    f = np.maximum(f, D_BORE / 2 - r)                                            # bore
    f = np.maximum(f, -cyl(D_CBORE / 2, L - CBORE, L + 1.0))                     # counterbore
    f = np.maximum(f, -np.maximum(GROOVE_D / 2 - r, np.maximum(GROOVE_Z0 - z, z - GROOVE_Z0 - GROOVE_W)))   # ring groove
    for k in range(N_HOLES):                                                     # flange holes; two lie on the cut y = 0
        a = 2 * np.pi * k / N_HOLES
        f = np.maximum(f, HOLE_D / 2 - np.hypot(x - HOLE_PCD / 2 * np.cos(a), y - HOLE_PCD / 2 * np.sin(a)))
    return f


BOX = ((-D_FLANGE / 2, -D_FLANGE / 2, 0.0), (D_FLANGE / 2, D_FLANGE / 2, L))

# ------------------------------------------------------------------------------------------------ the definition
REQ = {"REQ-B-001": "The shaft runs in the bore with an H7/g6 fit.",
       "REQ-B-002": "The bushing seats square on its flange and is held by four M4 screws.",
       "REQ-B-003": "A retaining ring on the body holds the bushing in its housing."}
pra = lambda n: ((f"REQ-B-{n:03d}", f"urn:example:bushing:requirement:{n:03d}"),)
CMM, HAND = "/CMM:100%/", "/HAND:LAS:5,0/"
rb, ro, rf, pc = D_BORE / 2, D_BODY / 2, D_FLANGE / 2, HOLE_PCD / 2

SPECS = [
    size("BORE", "DIA {nominal} +0.018/0 BORE [A]", "Bore diameter (H7), datum feature A", "Bore", D_BORE, (0.0, 0.018),
         ("dia", 14.0, rb, "b"), lambda m: 2 * m.rad(14.0, 4, 8), places=3, cc=(">CR:F>",), pra=pra(1), vpr=(CMM,)),
    tex("BORE-TEX", "Bore surface texture", "Bore", 0.8, stack="BORE", cc=(">MJ:F>",)),
    gdt("FACE", "perpendicularity", "PERPENDICULARITY 0.03 | A [B]", "Flange face square to A, datum feature B",
        # a face square to the axis: anchored at its outer edge, below, because the lengths from B stand above
        "Flange face", 0.03, ("pt", 0.0, -D_FLANGE / 2, "b"), cc=(">MJ:I>",), pra=pra(2), vpr=(CMM,)),
    size("BODY", "DIA {nominal} 0/-0.021 BODY", "Body diameter (h7): the fit in the housing", "Body", D_BODY, (0.021, 0.0),
         ("dia", 13.0, ro, "t"), lambda m: 2 * m.rad(13.0, 8, 12), places=3, cc=(">MJ:F>",), vpr=(CMM,)),
    gdt("BODY-RUNOUT", "runout", "CIRCULAR RUNOUT 0.03 | A", "Body runout to the bore", "Body", 0.03, stack="BODY"),
    size("FLANGE", "DIA {nominal} +/-0.10 FLANGE", "Flange diameter", "Flange", D_FLANGE, (0.10, 0.10),
         ("dia", 2.5, rf, "t"), lambda m: 2 * m.rad(2.5, 15.5, 17, theta=45), vpr=(HAND,)),
    size("FLANGE-T", "{nominal} +/-0.05 FLANGE THICKNESS", "Flange thickness from B", "Flange", T_FLANGE, (0.05, 0.05),
         ("len", 0.0, T_FLANGE, rf, rf, "t"), lambda m: m.ax(15.5, 4, 6, theta=45), vpr=(HAND,)),
    size("LENGTH", "{nominal} +/-0.10 OVERALL LENGTH", "Overall length from B", "Body", L, (0.10, 0.10),
         ("len", 0.0, L, rf, ro, "t"), lambda m: m.ax(9.0, 29, 31), places=1, vpr=(HAND,)),
    size("HOLES", "4X DIA {nominal} +0.10/0 THRU", "Flange hole diameter, clearance for M4", "Flange holes", HOLE_D,
         (0.0, 0.10), ("pt", 2.5, -pc + HOLE_D / 2, "b"), lambda m: (lambda r: r[1] - r[0])(m.radial(2.5, 9, 15.8)),
         count=4, vpr=(HAND,)),
    gdt("HOLES-POS", "position", "4X POSITION DIA 0.10 (M) | B | A", "Flange hole position to B and A", "Flange holes",
        0.10, stack="HOLES", count=4, cc=(">MJ:F>",), pra=pra(2), vpr=(CMM,)),
    basic("HOLES-PCD", "BASIC DIA {nominal} HOLE CIRCLE", "Basic diameter of the hole circle", "Flange holes", HOLE_PCD,
          None, lambda m: sum(m.radial(2.5, 9, 15.8)), places=0),      # the two walls of the hole on the cut: r1 + r2
    size("GROOVE", "DIA {nominal} 0/-0.10 RING GROOVE", "Retaining ring groove diameter", "Ring groove", GROOVE_D,
         (0.10, 0.0), ("dia", GROOVE_Z0 + GROOVE_W / 2, GROOVE_D / 2, "t"),
         lambda m: 2 * m.rad(GROOVE_Z0 + GROOVE_W / 2, 8, 9.9), vpr=(HAND,)),
    size("GROOVE-Z", "{nominal} +/-0.05 RING GROOVE FROM B", "Where the retaining ring holds the bushing", "Ring groove",
         GROOVE_Z0, (0.05, 0.05), ("len", 0.0, GROOVE_Z0, rf, ro, "t"), lambda m: m.ax(9.5, 21, 23), cc=(">CR:Z>",),
         pra=pra(3), vpr=(CMM,)),
    size("GROOVE-W", "{nominal} +0.10/0 RING GROOVE WIDTH", "Retaining ring groove width", "Ring groove", GROOVE_W,
         (0.0, 0.10), ("len", GROOVE_Z0, GROOVE_Z0 + GROOVE_W, ro, ro, "t"),
         lambda m: (lambda a: a[1] - a[0])(m.axial(9.5, 21, 25)), vpr=(HAND,)),
    size("CBORE", "DIA {nominal} +0.10/0 COUNTERBORE", "Counterbore diameter", "Counterbore", D_CBORE, (0.0, 0.10),
         ("dia", L - CBORE / 2, D_CBORE / 2, "b"), lambda m: 2 * m.rad(L - CBORE / 2, 6.5, 9), vpr=(HAND,)),
    size("CBORE-DEPTH", "{nominal} +/-0.10 COUNTERBORE DEPTH", "Counterbore depth from the end face", "Counterbore", CBORE,
         (0.10, 0.10), ("len", L - CBORE, L, -D_CBORE / 2, -D_CBORE / 2, "b"), lambda m: L - m.ax(7.0, 25, 27), vpr=(HAND,)),
    mass("MASS"),
    note("MATERIAL", "MATERIAL: CuSn8 (CW453K), EN 12163", "Material", cc=(">MJ:X>",), vpr=("/CERT/",)),
    note("EDGES", "BREAK SHARP EDGES 0.2 MAX", "Edges"),
    general_profile("GENERAL"),
]

BUSHING = Part(pid="EX-001", name="Flanged bushing", slug="flanged_bushing", field=field, box=BOX,
               material="Bronze CuSn8", density=8.8, datums={"A": "bore", "B": "flange face"}, specs=SPECS,
               frame="z = 0 at the flange face, the body towards +z", end_view=True)

if __name__ == "__main__":
    # the default is a folder in the current directory, never the skill folder; the definitions go beside "out"
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join("mbd_example", "out"))
    wrong = md.run([BUSHING], out, requirements=REQ, namespace="urn:example:bushing")
    mbd_drawing.main(out)
    sys.exit(1 if wrong else 0)
