# Faces with explicit boundaries, the solid, and the file

## Contents

1. Why explicit boundaries
2. The four kinds of edge
3. Shared seams
4. Building a face
5. Solid
6. Names, layers, STEP
7. Traps

## 1. Why explicit boundaries

A B-rep face is a surface plus loops of edges. Each edge has a 3D curve and, for each face it bounds, a curve in
that face's parameter space (a pcurve). Kernels can compute these by intersecting or projecting, and that is where
free-form models go wrong: a projection lands on the wrong branch, an intersection comes back in pieces, a boolean
drops a face and reports success.

Here every boundary is known in the face's own parameters, because the layout put it there. So give the kernel
everything: the surface, the pcurve, the 3D curve with the same parameter, and a tolerance that is the measured
gap between them. Then there is nothing left to guess, and the only kernel operations are "make edge", "make
wire", "make face", "sew".

`brep.make_face(surf, [loop])` takes loops of `Boundary` objects in order; `brep.rect_face(surf)` is the shortcut
for a whole surface or a parameter rectangle.

## 2. The four kinds of edge

| `Boundary` | 3D curve | pcurve | Accuracy |
|---|---|---|---|
| `Boundary([a, b], line=True)` along a parameter line | the surface's own iso curve | a straight line | exact |
| `Boundary([a, b], line=True)`, any other straight line in parameters | interpolated through points of the surface, densified until within tolerance | the straight line | to the target |
| `Boundary(uv, params)` | interpolated through the surface points at the nodes | interpolated through the nodes | measured, three times the gap becomes the tolerance |
| `Boundary(uv, params, c3=curve)` | **the given curve** (a neighbour's boundary) | solved in the same knots, tangents taken from the 3D curve | measured |

Rules that follow:

- Prefer parameter lines. Design the grids so that face boundaries are rows and columns.
- `params` is the curve parameter at each node and must increase. Use the neighbour's own parameter (its row or
  column parameter), so both faces describe the edge with the same parameterisation.
- Unevenly packed nodes make a cubic through them overshoot. Without `params` the nodes are re-sampled with graded
  spacing; with `params` you are responsible for sensible nodes.

## 3. Shared seams

Two faces that meet must agree on their common edge, or the sewing tolerance has to absorb the difference and the
strict reader may reject the result.

- **Same surface on both sides** (two faces cut from one surface, or with `fit.split_u`): the edge is a parameter
  line of both. Exact.
- **Solved patch next to solved patch**: build them from grids that share the boundary row, with the same
  parameters along it. Their boundary curves are then the same spline.
- **A face whose boundary is another face's edge but not its own parameter line** (a skin trimmed by a blend
  patch, an exact body trimmed by a designed curve): pass the other face's boundary curve as `c3`. For a patch
  `S` the boundary rows are `Curve(S.P[:, 0, :], S.tu, 3)` and `Curve(S.P[:, -1, :], S.tu, 3)`; use
  `Curve.reversed()` when the loop runs the other way. The nodes `uv` are the same points expressed in the trimmed
  face's parameters.
- **Vertices bit for bit.** Where two boundary pieces meet, copy the end point of one into the start of the next
  rather than computing it twice. Chain pieces by index, never by comparing floats.

The `c3` branch refuses a curve that is more than a few thousandths of a millimetre from the surface at the
nodes, and checks that the pcurve runs forward along the edge. That check is done in 3D on purpose: the two
parameters of a surface often have different units, and a test in parameter space gives false alarms.

## 4. Building a face

```python
from brep import Boundary, Curve, make_face, face_ok, why_invalid
L = lambda a, b, name="": Boundary([a, b], line=True, name=name)
seam = Curve(S_patch.P[:, 0, :], S_patch.tu, 3)                    # the patch's rim, as a 3D curve
loop = [Boundary(uv_nodes, rib_params, name="root", c3=seam),      # shared with the patch
        L([u1, v0], [u1, v1], "side"), L([u1, v1], [u0, v1], "end"), L([u0, v1], [u0, v0], "side")]
face, dev = make_face(S_skin, [loop])
assert face_ok(face), why_invalid(face)
```

- Loop orientation is free; the face is flipped if its area comes out negative. That is the only fix applied.
- Name each boundary: the error messages use the names.
- Check every face on its own (`face_ok`) before sewing, and collect all invalid ones into one error that names
  them with `why_invalid`. A face that is invalid alone will not be rescued by its neighbours.
- `dev` is the worst gap between a 3D edge and the surface; keep the largest per build in the record.

## 5. Solid

`assemble.mirror_faces` adds the other side with name suffixes. `assemble.sew_solid`:

1. sews at the first tolerance of a short ladder that leaves no free edge and no edge on more than two faces, and
   records that tolerance. Faces built as above close at the first steps;
2. makes one solid and orients it;
3. resets edge and vertex tolerances and lets the kernel recompute what each edge needs, because sewing leaves them
   at the sewing value;
4. replaces unbounded 2D lines used as pcurves by bounded splines, because a strict STEP reader can drop the line
   pcurve of a shortened parameter-line edge and leave the face invalid;
5. gives each face of the solid its name back by matching centre of area and area, and fails if any face cannot be
   found once;
6. requires a valid solid with exactly as many faces as went in.

If the faces do not close, look at the free edges before touching the ladder: the cause is a missing face, a face
on the wrong side of a seam, or two boundary curves that are not the same curve.

## 6. Names, layers, STEP

`assemble.write_step(path, solid, named, layer_of, colours, product)` writes AP242 in millimetres with one
product, one `MANIFOLD_SOLID_BREP`, every `ADVANCED_FACE` named, a layer and a colour per face, and the largest
measured tolerance (rounded up) as the header uncertainty.

- Keep the face order fixed in code (a list of names), so the file lists the same faces in the same order in
  every design; comparing designs is then a comparison of lists.
- File size follows the number of control points. Tens of megabytes for a body with large solved patches is
  normal; if it matters, loosen the interior fit target, not the edge target.
- Not every CAD system shows face names or layers on import, even when it reads the geometry perfectly. Say which
  parts of the structure were verified in the receiving system and which were only written.

## 7. Traps

- **A pcurve that folds by a few hundred-thousandths in parameter** is enough for `SelfIntersectingWire`. If a
  strict read reports that on an edge shared with a blend patch, suspect crossing ribs (layout-and-blends.md)
  before suspecting the reader.
- **Degenerate boundaries** (a parameter line of zero length, two nodes at the same place) raise at once; a fan
  apex shared by many ribs is handled by the rib functions but not by a generic boundary.
- **Evaluating a big patch point by point is slow.** Use `S(u, v, grid=True)` for grids; it contracts one
  direction at a time.
- **Kernel volume** can be wrong on free-form solids. `describe_light` reports the mesh volume beside it; trust
  that one, and compare volumes between designs only as a sanity check.
