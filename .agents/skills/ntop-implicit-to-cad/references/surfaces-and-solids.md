# Surfaces and solids: from the laws to a closed sharp solid

Function names refer to `scripts/occ_kit.py`.

## Contents

1. Skins written from the laws
2. Other faces of a body
3. Bodies without booleans: split, select, close
4. The sharp solid
5. Labels
6. Before writing: unify, tighten, bounded pcurves
7. Kernel traps, with what was seen

## 1. Skins written from the laws

A lofted body is a section curve whose control points move along the loft. If the section is a B-spline with control
points C_k and each C_k(w) is a law of the loft coordinate w, then

    S(u, w) = sum_k N_k(u) C_k(w)

is a tensor-product B-spline surface as soon as each C_k(w) is written as a spline in w. So:

- **Section direction: exact.** Use the model's own knots and degree. Nothing is sampled.
- **Loft direction: fitted to the laws.** Sample each control point's path densely (0.05 mm steps is cheap), fit a
  cubic spline by least squares on a knot vector that is refined until the largest misfit is under 0.0005 mm. Place
  knots at the breaks the laws declare (triple knots there), nowhere else. A kink found where no break is declared
  stops the build: it is a model question, not a fitting one.
- **Fit on the body's whole loft domain, then trim.** Never fit on the trimmed length: the trim moves with the
  parameters and the poles would move with it. A body that no parameter touches then has the same poles in every
  design, which is a cheap and strong check.
- **One face per surface.** Make faces as parameter rectangles of one surface (`face_rect`). Do not cut the surface
  itself at stations. Neighbouring faces of one surface are merged by `unify` anyway.
- **Bodies that only move** (a hinge, a slide): fit at the reference position, then move the poles rigidly
  (`transform`). The move is exact and the face layout cannot change.
- **Split a closed section** into two faces at its most curved point, or wherever the receiver's CAD splits
  it; a periodic face is harder for every downstream system.

Measured on lofted bodies: mean deviation from the model 0.0006 mm, 99.9 % within 0.01 mm, 160 to 700 control points
per face. Curvature across a seam inside a skin jumped by less than 5 %.

A formula that is not a spline (an analytic profile swept along a law) is handled the same way after fitting the
profile once in its own parameter: reached 0.007 mm.

## 2. Other faces of a body

| Feature of the model | Face in the CAD |
|---|---|
| Blunt thin edge of a loft | ruled face between the two end control curves of the skin |
| Edge closed with a half circle | exact rational arcs swept along the edge |
| Clip by a plane or a cylinder | the plane or cylinder itself, as a large face (`plane_face`, `cylinder_face`) |
| Clip by a free-form limit | a graph surface solved on the field and interpolated (`interp_surface`), fitted only near the body |
| End of a loft | plane cap, or the neighbour's surface |
| Split surface between a fixed and a moving piece | plane, or surface of revolution about the axis of the motion |

Prefer analytic surfaces wherever the model has them. A file was 68 MB because split and slab faces were dense spline
graphs (up to 250 by 140 poles each, in several copies); as planes, cylinders and surfaces of revolution they cost
nothing.

Overbuild every face: it must reach past the body on all sides, because the next step trims it.

## 3. Bodies without booleans: split, select, close

```python
pieces = occ.split(named_faces)                      # the kernel only intersects faces
kept, table = occ.select(pieces, body_field, tol=0.003, source_tol=fit_errors)
shape, sew_tol, free, many = occ.close([f for _, f, _ in kept])
solid = occ.solid(shape)
```

- `split` cuts every face by every other. It does not decide what is inside.
- `select` evaluates the body field at points inside each piece. On the body's surface the field is zero; a piece
  buried in the body or hanging outside is not. The band is 0.003 mm, widened per source face to four times that
  face's own measured fit error, so that a fitted face is accepted and a sliver thinner than a generous band is not.
  A piece too small to hold an interior point is judged on the middles of its edges and reported as a sliver.
- `close` sews at the tightest tolerance of a ladder that leaves no free edge. Exact faces close at 0.00001 mm.
- Print the selection table. It is the record of what was dropped and why, and the first place to look when a body
  does not close.

Then check the body both ways: points on the CAD faces in the field (worst value), and points on the model's skins to
the CAD (exact distance). Normal result: 0.0003 to 0.005 mm both ways, edge tolerance 0.0003 mm.

What split and select cannot see: a face nobody offered. If a clip is missing from the candidates the body still
closes, bigger than it should be. That is caught by counting named faces against the expected table and by the
CAD-to-model check (`selftest.py` step 7a shows it).

Free edges after selection usually mean one of: a grazing cut (the notebook's problem), a face that does not reach
far enough, a law break inside a face, or a selection band too tight for a fitted face.

## 4. The sharp solid

The same three steps over all bodies at once, with the union field: pieces of one body that lie inside another have a
negative union field and are dropped. Two bodies with coincident faces give one piece, listed once. Limit each body
field to the box of its solid plus a margin when you form the union (see the twin artefact in
[twin-and-model.md](twin-and-model.md)).

Build one half and mirror it when the model is symmetric (`mirror`); the two sides are then identical by construction.

The sharp solid is exact outside the blend bands. It is the guaranteed deliverable for every design of a sweep and the
base the blends are spliced into. Measured: one valid closed solid sewn at 0.00001 mm, largest tolerance 0.0003 mm,
within 0.007 mm of the model, on four designs of a sweep without a change of code.

## 5. Labels

Name each face from the model, not from the build order: the body whose field vanishes on the face, then the leaf of
that body (`<body>.<side>.<role>`, for example `B1.R.upper`, with `.p2`, `.p3` for further pieces of one surface).
Names must be the same in every design of a sweep; downstream scripts select by them. Layers and colours follow the
owner body. Owner of a blend face: decide one rule (for example the first of the two bodies in a fixed order) and
keep it; a reference CAD usually shows which body owns the fillet.

## 6. Before writing: unify, tighten, bounded pcurves

`occ.for_exchange(solid)` runs the three:

1. `unify` merges faces on one surface. Needed for exchange as well as tidiness: an edge between two faces of one
   surface is written with two pcurves on that surface, and a reader without repair attaches neither.
2. `tighten` resets tolerances, which sewing leaves at the sewing value, to what each edge needs.
3. `bounded_pcurves` replaces unbounded 2D lines used as pcurves by bounded curves. A strict reader dropped the line
   pcurve of a shortened iso-parametric edge and left the face invalid.

Relabel after `unify` (faces are new objects), or label by the field after this step as `selftest.py` does.

## 7. Kernel traps, with what was seen

| Operation | What happened | Do instead |
|---|---|---|
| Boolean common after a cut | returned nothing, no error | split, select, close |
| Boolean cut by a plane | left a piece uncut by a quarter of a millimetre | the same |
| Boolean clip of a body at a range end | returned an empty shape; the assembly went on and came out "valid" without that body | count against the expected table; exit on a shortfall |
| Cuts with free-form tools (half-space of a fitted face, slab of a face fitted to uneven points) | failed or hung | if a cut is unavoidable and ends up hidden, use a faceted all-planar copy of the tool; run risky operations on copies, in a child process with a timeout |
| Volume integral on long trimmed spline faces | a quarter of the true volume on a valid solid | `mesh_volume`, and compare the two |
| Point-grid surface approximation | a surface more than a metre off, face "valid" | `interp_surface`, error measured between grid points |
| Fillet engine | refuses neighbouring fillets, thin edges, long chains | plan the traced blend from the start |
| Tessellation at 0.02 mm | 0.6 mm off on long narrow spline faces | exact distances |
| Mesher after mirroring | hung on one skin face after a small extension of a neighbour | keep changes local; test meshing of every face at 0.5, 0.1 and 0.02 mm before delivery |
| Small-face repair | did nothing, or loosened edges to 0.7 mm | remove the cause in the model |
| STEP schema setting | ignored when set before the writer object exists: file came out AP214 | set it after creating the writer (`write_step` does) |
| Reader repair switch | lost when set before `ReadFile` | set between `ReadFile` and `TransferRoots` (`read_step` does) |
