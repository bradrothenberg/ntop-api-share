# The twin, the witness mesh, and what the notebook must be like

## Contents

1. The twin: generate, do not port
2. What the twin must expose
3. Reading the field tree instead of typing numbers
4. The nTop mesh as witness
5. Notebook defects the conversion finds, and the cure
6. Designing a notebook so that it converts

## 1. The twin: generate, do not port

The twin is a numpy function with the same value as the nTop field at any point. Everything downstream asks it
questions: is this piece of face on the body, where is the blend surface, what is the clip plane.

Best: write the model once in a form that emits the nTop recipe, the numpy evaluator and the CAD surfaces. Then there
is no port, no proof of a port, and most of the fidelity risk is gone. When that is done, native nTop values and twin
values agreed to 1e-12 mm on pilot bodies.

If the notebook exists already, port it and prove the port (the "does the port equal nTop" gate): evaluate both at a
few thousand probe points, inside, outside and near the surface, and compare. Use an "evaluate field at point" block
or export a field sample; for long lists pass the points as text, not item by item. Do not go on until they agree to
the accuracy you intend to claim.

Check the sign convention on a known-inside and a known-outside point before anything else (here: negative inside).

## 2. What the twin must expose

- One field per body before any blend, including its clips.
- The sharp union of all bodies (every blend width zero).
- The blended field, and per junction the two body fields and the blend width as a field or law, not as a number
  buried in an expression.
- For each lofted body: the control net as a function of the loft coordinate, the loft domain, and the breaks the
  laws declare (stations where a law changes slope).
- For bodies that only move with a parameter: the rigid transform, so the surface is fitted once and moved exactly.
- A way to build the twin from a parameter file alone, so that one command builds any design of a sweep.

Twin artefacts to expect: wrong-sign zones far from open sections (a loft field evaluated beyond its ends). Limit each
body field to the box of its solid plus a margin when forming unions, and fall back to the nTop mesh in such zones.

## 3. Reading the field tree instead of typing numbers

A body field is a tree: max (intersection) and min (union) of leaves, shifted by constants (clearances). Walk the tree
and classify each leaf by probing it at random points in the body's box:

| Leaf | Test | Becomes |
|---|---|---|
| plane | the field is affine in the coordinates (finite differences equal everywhere) | a half-space; point and normal measured from the field |
| cylinder | the field is a radius minus the distance to a line | axis and radius measured from the field |
| loft | registered by the caller | the skin faces |
| graph | any other smooth leaf whose zero set is a graph over a coordinate plane | points solved on a grid, interpolated, error measured between grid points, refined until it passes |

Surfaces of revolution about a known axis are written exactly as such. A model that mirrors with |y| is probed on one
side only. This is how clearances and clip positions arrive in the CAD as measured numbers that follow the parameters.

## 4. The nTop mesh as witness

The final check needs a description of the body that did not pass through your own code: a mesh nTop made of the
implicit. Keep it light (Mesh from Implicit by Adaptive Tets or the equivalent; see `ntop-meshing`): the mesh was 86 %
of a headless rebuild at 2.5 mm edge length, so a second mesh costs about one more run. Run heavy recipes headless.

- Its vertices lie on the implicit to a fraction of a micrometre; its facets do not. Measure from mesh vertices to
  the CAD (exact), never from the CAD to the facets for small claims. For the other direction evaluate the twin at
  points on the CAD faces, and use the mesh only as a coarse guard (0.5 mm) against a twin that is wrong.
- A mesh of an assembly can have small flakes and a high genus where bodies nearly touch. Topology (pieces,
  through-holes) is tested on the STEP, not on the mesh.
- Before any CAD work, look at the body nTop actually builds: mesh it and draw plane cuts through every junction.
  Evaluator numbers and averages have looked fine while the first native mesh showed an open groove between two
  bodies and missing blends.

## 5. Notebook defects the conversion finds, and the cure

| Found | Cause | Cure in the notebook |
|---|---|---|
| A slit a few tenths of a millimetre wide through a body | a clearance applied to each of two clip volumes separately | clip with the union of the volumes, shrunk once |
| Sliver faces and loose edges | a clip plane that grazes a surface | move the surface or the plane by half a millimetre |
| Bumps on the far face of a thin body, up to millimetres | bodies cut at the middle surface of a plate thinner than the blend width, so the blend reaches the other side | make each blend act on its own side only |
| A gap between two bodies that only the blend closes | the sharp bodies do not touch | make them overlap; a blend is not a filler |
| Steps of a fraction of the clearance where blended material meets a clip face | bodies clipped at one clearance, the blended assembly at another | one clearance, applied last |
| An open groove or a body that runs away | a law extrapolated beyond its first or last station | hold or bound laws outside their stations |
| A blend or offset that misbehaves near a face | the field is not a distance there (table bodies, sharp max) | do not blend or offset such a field; rebuild the body from distance-like parts |
| Thin stray fins | table cells of near-zero thickness | remove them at the source |
| An exposed end cut | one body's edge runs past the neighbour's | trim in the model |

The CAD is built without the defect where that is unambiguous (the slit, the gap), and the report says so. Do not
reproduce a defect faithfully and do not silently hide one.

## 6. Designing a notebook so that it converts

- Bodies overlap by more than the largest blend width and offset; nothing is coincident or tangent.
- One clearance, applied once, to the union.
- No grazing cuts.
- Blends between bodies as explicit smooth unions with the width as a named value or field, one per junction, each
  labelled, so the pairs can be read from the tree.
- Laws declare their breaks; no break inside a piece that will be one face.
- Adjustable pieces are separate bodies moved rigidly, split on surfaces that are planes or surfaces of revolution
  about the axis they turn on.
- Every parameter range is checked at both ends in nTop: a range end that makes a thin sheet or a neck is not a
  usable range, whatever the evaluator says.
