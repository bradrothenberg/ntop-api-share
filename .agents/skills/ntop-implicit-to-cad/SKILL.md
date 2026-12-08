---
name: ntop-implicit-to-cad
description: Rebuild an nTop implicit model as a clean STEP solid (few feature-aligned faces, closed solids, names, layers) by writing the surfaces from the model's own equations as a numpy twin, then proving the file against the nTop body. Use when nTop geometry must become B-rep, NURBS or STEP and the model's laws are available as code or worth porting, when choosing between nTop's CAD Body from Implicit Body or Quad Mesh and a rebuilt B-rep, or to audit an exported STEP (strict read, exact deviation). With only the open notebook and no twin, use ntop-implicit-to-cad-live; for design-intent rebuilds of aircraft OMLs, aircraft-oml-to-step.
metadata:
  release: external
  audience: public
---

# nTop implicit to CAD

An implicit body is a formula. If the formula is known, the CAD surfaces can be written from the same formula:
a lofted body is already a spline surface, a clip is already a plane or a cylinder. That gives a STEP file with a few
hundred faces that follow the features, accurate to a thousandth of a millimetre, in minutes and without an nTop run.
Converting the meshed or voxelised body gives hundreds of patches per body that follow nothing.

So the work is: read the model, write its surfaces, join them, trace the blends on the field, add the structure the
receiver expects, and prove the file. This skill gives the order, the traps and the checks. It was learned on an
assembly of lofted bodies and plates with blended junctions, built over a parameter sweep; the method is general.

Before console work, load `ntop-beta-feedback`, then `ntop-notebook-api` for console mechanics; for the model itself
use `ntop-modeling`; for meshes `ntop-meshing`.

Sibling skills: `ntop-implicit-to-cad-live` builds the same kind of file with no twin, by solving surface points on
the live nTop field (a tenth of the accuracy, but no port). `aircraft-oml-to-step` rebuilds aircraft outer mold lines
from design intent, including deliberate changes to the source, rather than reproducing the implicit body.

## Three sources, three roles

| Source | Role | Never use it for |
|---|---|---|
| The model's equations, as a numpy evaluator (the "twin") | All geometry: surfaces, clips, which piece belongs to the body, blend rows | n/a |
| A mesh of the body made by nTop | Independent witness in the final check | Geometry. A mesh is never converted |
| A reference CAD from the receiver, if there is one | Structure only: layers, names, colours, how a body is split into faces, which body owns a fillet | Faces. Do not move or refit the receiver's faces onto the implicit unless the user asks for exactly that |

Say which route you are taking before investing in it, and ask if the role of a reference CAD is not clear. A route
that reuses the receiver's faces defeats the purpose when the point is to show CAD coming out of nTop.

## Choose the route

Read [routes.md](references/routes.md) when the choice is open or the user asks about nTop's converter blocks.

| The model is | Route |
|---|---|
| Closed-form surfaces: section splines with laws along the loft, primitives, clips, blends | Write the surfaces from the laws. This skill's main route |
| A notebook with no twin | Port it to numpy and prove the port against nTop probes, then as above; or, when a port is not worth it, solve the surfaces on the live field with `ntop-implicit-to-cad-live`. Better: generate notebook and twin from one source next time |
| Tabulated or sampled bodies, no laws | Rows of points solved on the field, interpolated, sewn; expect a tenth of the accuracy |
| Lattices, topology-optimised or organic shapes with no feature structure | nTop's converter blocks, or deliver a mesh. The rebuilt route has nothing to align to |

nTop's own CAD Body from Implicit Body is not a route to an editable solid: on one lofted body it took 14 minutes at
0.5 mm tolerance for 847 unaligned bicubic patches and 31 MB, and did not finish at 0.1 mm in 45 minutes.

## The pipeline

Work in this order. Each stage ends with its own measurement; do not start the next on an unmeasured result.

1. **Twin.** Get the model as a function of points: one field per body before any blend, the sharp union, the
   blended field, and the blend width as data. Prove it equals nTop on probe points. See
   [twin-and-model.md](references/twin-and-model.md).
2. **Inventory.** List bodies, their kind (loft, primitive, plate), their clips, the joins and blend widths, and the
   breaks the laws declare. Read clip planes, cylinders and clearances from the field tree by probing; type no number.
3. **Skins.** One spline surface per lofted body and side, exact along the section, fitted to the laws along the loft
   on the body's whole domain. [surfaces-and-solids.md](references/surfaces-and-solids.md).
4. **Bodies.** Offer every candidate face of a body (skins, clip faces, end faces), split them against each other,
   keep the pieces on which the body field is zero, sew. No kernel boolean decides what is inside.
5. **Sharp solid.** The same split, select and sew over all bodies with the union field. This solid is exact outside
   the blend bands and is the guaranteed deliverable for every design.
6. **Junction blends.** Rows of points solved on the blended field, interpolated into faces, spliced in place of the
   sharp corner. Stretch by stretch; a stretch that fails its check stays sharp and is listed.
   [junction-blends.md](references/junction-blends.md).
7. **Structure and export.** Mirror, label faces from the fields, write AP242 with names, layers, colours and the
   measured tolerance in the header. [export-and-gates.md](references/export-and-gates.md).
8. **Gates.** On the file as read back: strict read, both-way exact distances with the nTop mesh as witness, counts
   against an expected table, read-back in nTop. Then report, including what is still approximate.

## Rules that cost a day when ignored

- **Never trust a kernel result you did not measure against the model.** Booleans on free-form bodies returned an
  empty shape, left a piece uncut, and lost a whole body at one end of a parameter range, each time with a "valid"
  result. Volumes came out at a quarter of the truth. Point-grid surface fitting returned a face a metre away.
- **"Valid" means valid with the reader's repair off.** A solid that passes only after the STEP reader's default
  repair arrived in a second kernel as hundreds of one-face bodies. Read back with `read_step(path, fix=False)`.
- **Measure small distances exactly.** A tessellation asked for 0.02 mm was 0.6 mm off on long narrow faces. Any claim
  under 0.1 mm needs point-to-surface distances.
- **Measure both ways.** CAD to model misses what the CAD lacks; model to CAD misses what the CAD adds.
- **Samples must lie inside the face.** Triangle centroids of a thin face can fall outside it and report a failure
  that is not there. Project and classify (`points_in_face`).
- **No typed constant in the build.** A station, limit or start value copied from the nominal design breaks on the
  first design where the layout changes. Read every number from the twin, and scan the code for literals.
- **Count what you built against what you expected.** Bodies, solids per body, named faces. A build that is short
  exits with an error, never with a "valid" smaller model.
- **Do not widen a sewing tolerance until a wrong shape closes.** Faces written from one model sew at 0.00001 mm.
  Free edges at 0.005 mm mean a face is missing or in the wrong place.
- **Fit on the whole domain, trim afterwards**, and make faces as parameter rectangles of one surface. Cutting a
  surface at stations and trimming it again produced edges that a strict reader rejects.

## Tools in `scripts/`

They need Python with `numpy`, `scipy` and `cadquery-ocp` (tested with Python 3.13, numpy 2.5, scipy 1.18,
cadquery-ocp 8.0.1). Run the self-test once in a new environment before trusting the kit; `<skill>` is this folder.

```powershell
uv run --with numpy --with scipy --with cadquery-ocp python "<skill>/scripts/selftest.py"
```

| Script | Use |
|---|---|
| `occ_kit.py` | Library: surfaces from poles, split / select / close, exchange clean-up, AP242 writer with names, layers and colours, strict reader, exact distances |
| `blend_field.py` | Library: blend profile, vectorised Newton and bisection for rows on a field |
| `step_audit.py <file.step>` | What the file declares and what a kernel reads from it, repair off and on. Exit code 2 on failure |
| `exact_distance.py <file.step> <points>` | Exact distances from points (`.npy`, `.csv`, `.stl` vertices) to the faces, whole and per zone |
| `selftest.py` | The whole route on a small body in under a minute, with two planted defects the checks must catch |

The scripts check a file; they do not know your design intent. A passing audit says the file is sound, not that the
shape is right.

`scripts/occ_kit.py` is the same file in `ntop-implicit-to-cad` and `ntop-implicit-to-cad-live`. Change both copies together.

## Default acceptance criteria

Adjust to the contract with the receiver, and write them down before the build. Measure the source first: criteria
written before the first measurement tend to fail as worded.

| Check | Default |
|---|---|
| Each file, repair off | valid; declared number of solids; no free edge; no loose face |
| Edge and vertex tolerance | 0.005 mm on the sharp solid, 0.01 mm on the blended solid; header carries the measured value |
| Skins against the model | worst 0.02 mm, both ways (0.001 mm is normal) |
| Whole body, model to CAD, nTop mesh vertices | 99.5 % within 0.05 mm outside listed zones; worst point and its place reported |
| Blend rims | tangent within 0.5 degrees; share within 0.1 degree reported |
| Faces | none under 1 mm2 unless listed with its cause; at most about 1,500 control points per face |
| Structure | one product, millimetres, AP242, names and layers as agreed, same names in every design |
| Second kernel | imports into nTop with healing off as the declared number of bodies, each meshing closed |

## Parameter sweeps

A build that works at nominal proves little. Three failure kinds appeared as soon as parameters moved: a layout change
(a junction's rows run into something else), a silent kernel loss (a body gone, result "valid"), and a typed constant.
What makes a build survive a sweep is in [junction-blends.md](references/junction-blends.md) and
[export-and-gates.md](references/export-and-gates.md): junctions cut into stretches that close one by one, a junction
signature computed from the twin to tell which designs share a layout, the expected table, the constant scan, and a
class per design (every junction traced, or listed junctions left sharp). Test on swept designs in the first hours.

## What the conversion tells you about the notebook

Converting a model is the cheapest audit of it. Expect to find slits from clearances applied per volume, cuts that
graze a surface and leave slivers, blends that show through a thin body, laws extrapolated past their last station,
and fields that are not distances. Report them and fix them in the notebook, not in the CAD.
[twin-and-model.md](references/twin-and-model.md) lists them with the cure for each.

## Report

State per file: how it was built, the checks with numbers, and every zone that is approximate with its worst distance
and the reason. Separate fidelity to the nTop body from validity of the file. A good median with an unmentioned 2 mm
zone is a wrong report. For numbers from a finished job and the time each stage took, see
[worked-example.md](references/worked-example.md).
