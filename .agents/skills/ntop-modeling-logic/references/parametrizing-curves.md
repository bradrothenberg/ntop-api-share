# Parametrizing curves

For "make these curves parametric" requests on a profile given as hard-coded control
points: a sketch someone typed in, an imported profile, or the output of an earlier
script. The goal is a small set of design-intent parameters that reproduce the original
exactly at their defaults and keep its character when they change.

This was worked once, on an aircraft forebody profile: two cubic splines joined by a
line, 15 parameters, with defaults reproducing the original to 1e-4 mm. Treat it as a
pattern, not a rule set.

## 1. Record what's there

List each curve, its degree and its control points in order, and note which points two
curves share (those are the joins). Keep the original coordinates: they are the
regression target.

## 2. Work out the shape family before choosing parameters

Compute these from the points, not by eye:

- **End tangent angles** of each curve (its first and last control-polygon legs).
- **Each join's continuity.** Compare the tangent angles across it. A match to within
  rounding means G1 (tangent), so enforce it. A clear difference (several degrees) is a
  crease, so keep it as an explicit angle parameter. A small mismatch could be either,
  so **ask the user** which joins are meant to be smooth. Otherwise a sketching
  accident gets locked in as a feature.
- **Curvature character:** where the control polygon turns one way and then the other
  (an inflection), and which regions are convex or concave. Parameters should not be
  able to flip these within their documented ranges.
- **Handle lengths** (first and last legs) relative to the segment's length.

## 3. Choose design-intent parameters

Prefer quantities a designer would name over raw coordinates:

| Kind | Example | Why |
|---|---|---|
| One anchor point | nose X, Y | Moves the whole profile. |
| Per segment: run and rise | segment length, height gained | Each segment is placed relative to the previous one, so lengthening one carries the rest along. |
| End tangent angles | start slope, end slope | Directly controls the shape at joins. |
| Crease angle, relative | end slope = next segment's angle − crease | The crease keeps its size when the neighbouring angle changes. |
| Handle "fullness" | handle length ÷ segment run | Dimensionless, so the curve keeps its character when stretched. |

Enforce tangent joins by construction: the next curve's first handle runs along the
previous segment's end direction, so no parameter can break the join. Document each
parameter's suggested range next to it, and note which ranges protect the
shape family (for example, "keep above X so the region stays convex").

## 4. Drive the points from the parameters

Make the parameters the model's only inputs, with defaults set from the computed values
to enough decimals to reproduce the original. Compute each control point from the
parameters with math blocks, not by hand, and feed the points into the curve blocks.
Give anything used more than once its own name.

## 5. Verify

- **Defaults reproduce the original.** Compare each computed control point with the
  recorded coordinates. Expect agreement to the rounding of the defaults.
- **Constraints hold under change.** Move one or two parameters well away from their
  defaults (for example an angle by 5–10°), recompute the join angles from the new
  points, and check that tangent joins still match and creases keep their value.
- **Downstream geometry still builds** at both the defaults and the moved values.
