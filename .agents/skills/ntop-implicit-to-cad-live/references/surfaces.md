# Surfaces: exact where possible, solved and refined elsewhere

## Contents

1. Three kinds of surface
2. Parameterising a solved surface
3. Where to put the points
4. Fit, measure, refine
5. Ridges, flats and end planes
6. When the target is not met

## 1. Three kinds of surface

| Kind | When | Error |
|---|---|---|
| Written exactly | The block's construction is a known surface: a plane, a cylinder, a conic section swept on rails (a rational quadratic NURBS), a spline loft | Rounding only; prove it on the oracle once |
| Solved grid, interpolated | Everything else that is smooth | The fit error between data points, measured on the field |
| Derived | A plane through a solved outline; a ruled surface between two solved curves | That of the curves |

Take the exact route whenever the notebook's own construction allows it. It removes fit error, costs nothing per
design, and gives the smallest file. Prove an exact surface by evaluating the field on a few thousand of its
points; expect agreement near machine precision in the model's units, and stop if you do not get it.

`brep.Surf(poles, tu, tv, du, dv, weights)` holds any tensor-product B-spline, rational or not, with numpy
evaluation (`S(u, v)`, `S(u, v, grid=True)`, `S.deriv`, `S.normal`) and a kernel handle (`S.occ()`).

## 2. Parameterising a solved surface

A solved surface is a rectangular grid of points `[nu, nv, 3]` at parameters `pu`, `pv`, interpolated with
not-a-knot cubics (`brep.interp_surf`). The grid decides the quality.

- **Rows and columns should follow the features**: sections along a loft axis, rows from one boundary to the
  opposite one. Then the face's edges are parameter lines of its own surface, which are exact.
- **Use a parameter that is smooth through high curvature.** Around a rounded front of a section, arc length
  changes too fast; a parameter whose square is the distance along the section (so the surface is smooth in the
  parameter through the rounded front) resolves it with few points.
- **Scale parameters in millimetres** where rows are unevenly spaced: the mean distance between neighbouring rows
  as the parameter step keeps the patch well conditioned however densely the rows are packed.
- **Monotone parameters.** `pu` and `pv` must increase; flip an array rather than passing a decreasing one.

## 3. Where to put the points

Start coarse and let refinement find the rest, but cluster by rule where you already know the surface bends:
near rounded edges, near the ends of a blend, at stations where a law changes. Clustering by rule (from the
inputs) rather than from the solved shape keeps the grid the same kind in every design.

Rows must contain the layout's special points exactly: a vertex, a station where two faces meet, a symmetry
plane. Put them in the grid as data sites, never as interpolated positions, and where a row must lie in a plane
(symmetry), make its coordinates exact rather than within rounding of exact.

## 4. Fit, measure, refine

`fit.refine(solve, pu, pv, field, tol, ...)` is the loop:

1. `solve(pu, pv)` returns the grid of points (one or a few oracle round trips).
2. Interpolate.
3. `fit.mid_error` evaluates the field **on the fitted surface between the data points**: at the middle of every
   interval in u, in v, and at cell centres. At the data points the error is zero by construction, so this is the
   honest measure.
4. Split only the intervals whose error exceeds 0.6 of the target, and repeat.

Notes:

- The field is not a distance, so the number is in "field millimetres". It drives refinement well. The claim in
  the report comes from the gates, which measure exact distances.
- Give the surface's own edges a tighter target (`edge_tol`) than its interior when they are shared with other
  faces: seams then close at a small tolerance.
- Keep symmetric sites symmetric (`symmetric_u=True`) when two faces are cut from one surface at the middle.
- Each round is cached under its own name, so a rerun continues where the last one stopped.
- Typical targets: a few thousandths of a millimetre inside a face, one thousandth on shared edges. A grid of a
  few thousand points per face is normal; tens of thousands means the parameterisation fights the shape.

## 5. Ridges, flats and end planes

- **Two faces of one surface.** Where the layout wants an edge along a smooth ridge (the front of a section, a
  crest), fit one surface across it and cut it with `fit.split_u(S, u0)`. Knot insertion is exact: both faces are
  the same surface, the edge is shared exactly, and tangency across it is perfect.
- **A narrow flat between two skins** is the ruled surface between the first and the last row of poles of the skin
  surface (degree 1 across, the skin's degree along). Its edges are then the skin's own boundary curves.
- **A flat end** is a plane (`brep.plane_surf`, parameters in millimetres along two axes, so pcurves are exact),
  bounded by the end row of the skin given as `Boundary(uv, params)` with the skin's own parameters. Report how far
  the solved outline is out of plane.
- **A solved surface next to an exact one.** The solved patch must meet the exact surface along their common rim.
  Measure the gap along the rim directly (evaluate both; no field needed) and refine the cells the rim passes
  through until it is within half the fit target.

## 6. When the target is not met

Some surfaces will not reach the target: a field with creases (a round blend of a field that is not a distance has
them), a region where two blends overlap. Fit through the creases, do not chase them with points; stop at a round
limit; record the residual per surface in the build record; and let the gates decide. The report then names the
face, its worst distance and the cause. A surface that silently stops refining and is reported as fitted is the
thing to avoid, which is why `refine` returns `converged`.
