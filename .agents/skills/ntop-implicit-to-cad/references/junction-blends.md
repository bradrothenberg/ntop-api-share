# Junction blends: from a smooth union to CAD faces

Function names refer to `scripts/blend_field.py` and `scripts/occ_kit.py`.

## Contents

1. What a blend is, in the model and in the CAD
2. Rows on the field
3. Where a row must stop: classes
4. Stretches
5. Faces and splice
6. Ends: plane end faces and run-outs
7. Checks
8. Sweeps: the junction signature
9. What is known to be hard

## 1. What a blend is, in the model and in the CAD

The model joins bodies A and B (fields a and b, negative inside) with a smooth union of width k. The blended field
equals min(a, b) wherever |a - b| >= k and lies below both inside that band. In the CAD the blended solid is the sharp
solid with, along each concave edge between A and B, a blend face whose two long edges are the contact curves (on A
where b = k, on B where a = k) and whose cross-section is the blend profile. Outside the bands nothing changes.

Read the blend formula from the model. `blend_field.sminq` is one formula (a compact quartic); pass your own as
`blend=`. If the formula is not known, calibrate on the field: the blended value at the sharp corner gives the width
(for `sminq`, k = -16/3 F at a = b = 0), and the profile can be sampled directly. A rolling-ball fillet is not the
same surface: for this formula in a right-angle corner the nearest fillet radius is about two thirds of k, and using
it left 0.2 to 0.4 mm mean and up to 2 mm worst error in the junction zones.

The width may be a field (a blend that narrows towards a thin edge). Evaluate it per row.

## 2. Rows on the field

A row is a set of points across the blend, each on the blended surface:

1. `profile(k, n)` gives n pairs (a_i, b_i) from the contact on B to the contact on A.
2. For each pair, solve for the point where the two body fields take those values. Choose two free coordinates per
   row so the system is square: in the plane normal to the sharp edge, or, for a loft meeting a plate, start on the
   loft's skin at a section parameter, leave it along the section normal by b_i, and solve the loft coordinate so the
   plate field equals a_i. Rows that follow a body's own parametrisation give the cleanest faces.
3. `newton(fun, x0, free)` solves all points at once with a finite-difference Jacobian. Start from the sharp corner.
   Points reach the field to 1e-7 mm or better.

Start values are only guesses; the solver works from the fields. That is why this part survives parameter changes.

## 3. Where a row must stop: classes

Class every row by field tests alone:

| Class | Meaning | Test |
|---|---|---|
| `full` | both contacts on the skins of A and B | default |
| `third` | a third body is nearer than the blend somewhere on the row; a crease with another blend follows | third body's field below the blend's |
| `clip` | a contact lands on a clip face of A or B | which leaf of the body is active at the contact |
| `off` | a contact leaves the body, past a thin edge or an outline | body field's active leaf is an end or edge leaf |
| `floor` | the width law is at its floor: the model itself is sharp there | k below a floor |
| `bad` | the solve did not converge or the row folds | residual, monotonic order of the points |

Expect 8 to 20 % of rows near thin-edge corners and tightly curved fronts not to be `full`. Behind a blunt thin edge the body field is
the distance behind its end plane, so the true blend has a fan face behind the edge and two mitre lines. Between two
neighbouring bodies on the same plate the two blends meet in a crease: it is where the two blended fields are equal,
and it can be solved from both sides (the two solutions agreed on its end points and corner).

## 4. Stretches

Cut each junction into stretches: maximal runs of rows of one class (short runs join a neighbour). Each stretch is
built, closed and checked on its own. A stretch that fails stays sharp, alone, and is listed with its worst distance.

This is the main lesson of running a junction builder over a sweep. A builder with one face layout per junction,
fixed at nominal, is all or nothing: on a swept design where one body's thin edge slid past the plate it met, the rows
still solved, the expected layout was gone, 56 edges stayed open and every junction of that group was lost.

| Stretch class | Build | If its check fails |
|---|---|---|
| `full` | one face through the rows, long edges on the contact curves | stays sharp, listed |
| `third` | two faces meeting on the crease | stays sharp, listed |
| `floor` | nothing; the neighbour ends on a plane end face | n/a |
| `clip`, `off`, `bad` | sharp, listed (a later version may cut the face by the clip surface) | n/a |

The extent of a junction is found on the sharp solid: its concave edges whose two faces belong to bodies that the
model blends. The pairs and their width fields are read from the twin.

## 5. Faces and splice

- **Faces.** Cut each grid of rows where its outer boundary changes kind, and interpolate with `interp_surface`
  (parameters from `arc`). Between the grid points such faces were within 0.00002 mm of the field (0.008 mm on crease
  faces). Least squares with fewer poles is the next step if file size matters; measure it.
- **Fences.** A fence is a narrow strip normal to a body face along a contact curve. Split the body faces with the
  fences, then select with the *blended* field: a piece under the blend has a negative value and is dropped. Same
  split, select and close as for the bodies; no fillet and no boolean of the new faces.
- **Sew.** The blend face meets the body tangentially, so its long edges are sewn to the cut edges, not intersected.
  Sewing closed at 0.001 to 0.005 mm. If parts of a contact curve do not sew, rebuild the blend face between the two
  fence-cut curves themselves instead of loosening the tolerance.

Use the model's symmetry: build one side, mirror.

## 6. Ends: plane end faces and run-outs

A traced stretch next to a sharp one needs an end.

- **Plane end face** in the last row plane: a small step, simple and robust. Never taper a face to a point: a face
  with a collapsed side fails strict readers.
- **Run-out**: the blend width taken to zero over a short length (15 to 20 mm was used), giving a smooth end. These
  faces are designed, not read from the field: say so in the report and give their deviation (they carried up to
  2 mm where the model's blend wraps around another edge).

Typical places where the model's blend has no clean end: it is cut by another face, it wraps around a body's rounded edge, or
the two bodies stop touching and only the blend fills the gap. Stop before, and list the zone.

## 7. Checks

Per stretch and per junction zone, exact distances both ways:

- nTop mesh vertices in the zone to the CAD: 99.5 % within 0.05 mm, worst 0.5 mm, for a traced zone. Reached on traced
  stretches: mean 0.000 to 0.005 mm, worst 0.00 to 0.07 mm, against 0.2 to 0.4 mm mean with kernel fillets and 0.7 mm
  where a junction had been left sharp.
- CAD blend faces to the blended field between the grid points.
- Rim tangency against the body faces: 94 % of rim length within 0.1 degree was reached; the rest were real edges of
  the model. Gate at 0.5 degrees.
- Edge tolerance at most 0.01 mm; strict read; no face under 1 mm2 that is not listed.

Define zones from the model fields (points where both body fields are within the band), so they hold for any design.
A zone table with the same numbers in two designs means the changed parameter does not move that junction: it was not
tested by that design.

## 8. Sweeps: the junction signature

Before any CAD, compute for each design a short key from the twin alone: per junction, the sequence of row classes
along it (for example `B1:E|B2:E-En-E-En-E|...`). Designs with the same key share a layout; a new key is a new
sequence of stretches and deserves a look before the batch. It costs seconds per design and predicted the design on
which the fixed-layout builder failed.

## 9. What is known to be hard

- Closing a stretch: contact curves of interpolated blend faces that do not sew to fence cuts on long skin faces with
  hundreds of knot spans; end-plane cuts that leave open seams near stretch ends. Keep end tools inside the fillet
  section, or split only the two body faces of the junction with them.
- Blends on bodies cut at the middle of a thin plate reach the far side. Fix the notebook so each blend acts on its
  own side; then a row never has to cross the plate.
- A junction no swept design moves is untested away from nominal. Choose sweep designs that move every junction.
- Budget: tracing is the long pole of the whole job. Fix a time box per junction family, and ship sharp what does not
  close inside it. A sharp junction with its zone listed is an honest deliverable; a half-closed blend is not.
