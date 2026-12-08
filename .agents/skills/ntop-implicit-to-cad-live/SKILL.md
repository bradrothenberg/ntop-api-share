---
name: ntop-implicit-to-cad-live
description: Rebuild an nTop implicit body as a clean, closed STEP solid straight from the open notebook when no code version of the model exists. nTop is queried as a field, surface points are solved on it, and B-spline faces are built in a fixed, named layout that stays the same across a parameter sweep; the file is then checked against the live body. Use for nTop to STEP when the running notebook is the only source, including blends that must become real faces and sweeps run unattended. If the model's equations exist as code, use ntop-implicit-to-cad; for design-intent rebuilds of aircraft OMLs, aircraft-oml-to-step.
metadata:
  release: external
  audience: public
---

# nTop implicit to CAD, from the live notebook

An implicit body is a field: negative inside, zero on the surface. nTop can evaluate that field at any point you
give it. That is enough to write a CAD model: choose where the faces go, find points where the field is zero, put
B-spline surfaces through them, bound each face with explicit curves, sew, and write STEP. Nothing is meshed, no
kernel boolean is used, and nothing is healed, so the result is a few faces that follow the features and it reads
the same in every CAD system.

Use this route when the notebook is the only description of the model. If the model's formulas exist as code (a
"twin"), `ntop-implicit-to-cad` is faster and exact, and its kernel kit is the one bundled here. The two routes
share the gates and can be mixed: write exactly what you know exactly, solve the rest.

Load `ntop-beta-feedback` and `ntop-notebook-api` first: this skill assumes their console rules (one statement per
line, never send `exit()`, named variables for anything that is probed).

## The pipeline

Each stage ends with a measurement. Do not start the next stage on a result you have not measured.

1. **Set the design and read it back.** Set inputs through the Notebook API, wait for the rebuild, then export the
   notebook as a recipe and read every number the build needs from that file. See
   [field-oracle.md](references/field-oracle.md).
2. **Open the field oracle.** One persistent console session; each body you need becomes a callable field: the
   bodies before the blend, and the finished blended body. Same reference.
3. **Decide the face layout.** Which faces exist, what bounds them, what they are called. This is the design step
   of the whole job and it comes before any surface. See [layout-and-blends.md](references/layout-and-blends.md).
4. **Get the surfaces.** Per face: written exactly from the construction where that is known, otherwise a grid of
   points solved on the field, interpolated, and refined where the field says the fit is off. See
   [surfaces.md](references/surfaces.md).
5. **Build the faces.** A face is a surface plus a closed loop of edges. Every edge has a 3D curve and a curve in
   the surface's own parameters. Faces that meet use the same 3D curve. See
   [faces-and-solid.md](references/faces-and-solid.md).
6. **Close the solid.** Mirror if the body is symmetric, sew at the smallest tolerance that closes, make one solid,
   bring tolerances down to the real gaps, give every face its name back.
7. **Write AP242.** Millimetres, one product, every face named, layers, colours, measured tolerance in the header.
8. **Gate the file as read back from disk.** Strict read with reader repair off, the field evaluated on the CAD
   faces, and exact distances from points found on the field to the CAD faces. See
   [gates-and-report.md](references/gates-and-report.md).

## Decide the layout before anything else

Ask what must stay the same. If the receiver will reference faces (mates, drawings, a sweep that is compared
design by design), the layout is a contract: the same number of faces, the same names, the same neighbours, in
every design. That rules out the obvious choice of letting face boundaries follow where a blend happens to end,
because that outline is irregular and moves with every parameter.

Instead, bound faces by curves you design: a section just outside all blend activity, curves in a symmetry plane,
smooth curves on a body placed with a margin beyond the activity. Inside such a zone, wherever the blend is not
active, the face simply reproduces the underlying body. A design that cannot have the layout must stop with the
reason (`LayoutError`); it must never come out as a valid model with different faces.

## Rules that keep the build robust

- **One source of numbers.** Read the parameters back from the notebook; type none. A constant copied from the
  nominal design breaks on the first design where it matters, silently.
- **The field is not a distance.** Use `|field|` to drive refinement, and exact point-to-surface distances for
  every accuracy claim.
- **Place boundaries by measurement, with a margin.** Find where a blend acts by comparing the blended field with
  the sharp union, then put the designed boundary beyond that. Afterwards check that the boundary really lies where
  the blend is inactive.
- **Solve all points at once.** One round trip costs about the same for ten points as for ten thousand. Every
  root-finding iteration should be a single call for the whole array.
- **Neighbours share one curve.** Two interpolants through the same points are two different curves. Give the
  second face the first face's own boundary curve, and identical vertices, so seams close by construction.
- **A patch can lie on the surface and still be wrong.** Rows that cross make a surface that overlaps itself in a
  sliver. Its distance to the true surface is zero, so no distance gate sees it. Check for folds at build time and
  read the file strictly.
- **"Valid" means valid with the reader's repair off.** A file that is only valid after repair arrives elsewhere
  as loose faces.
- **Do not widen the sewing tolerance until a wrong shape closes.** Faces built this way close within about a
  thousandth of a millimetre. Needing much more means a face is missing or misplaced.
- **A design that does not fit is a result.** Report it with its reason; do not relax a check to make it pass.
- **Cache per stage, keyed on the parameters.** Solving is the slow part. With the solved points on disk, faces,
  solid, file and offline checks can be rebuilt without nTop, which makes debugging a failed design cheap.

## Scripts

Python with `numpy`, `scipy` and `cadquery-ocp`. Run the self-test once in a new environment; it needs no nTop and
plants four defects that the checks must catch. `<skill>` is this folder.

```powershell
uv run --with numpy --with scipy --with cadquery-ocp python "<skill>/scripts/selftest.py"
```

| Script | Use |
|---|---|
| `oracle.py` | `connect(fields, workdir)`: console session and field oracle. `AnalyticOracle` gives the same interface over Python functions |
| `console_helpers.py` | Loaded into the nTop console by `oracle.py`; builds and drives the probe blocks |
| `notebook_params.py` | Set inputs, wait for the rebuild, export the recipe and read values from it |
| `solve.py` | Vectorised root finding: `scan_bracket`, `bracket_root`, `ray_root` |
| `fit.py` | Stage cache, `mid_error`, `refine` (solve, fit, measure, split), `split_u`, blend activity |
| `brep.py` | Surfaces and curves with numpy evaluation, faces with explicit boundaries, rib patches that cannot fold |
| `assemble.py` | Mirror, sew, solid, names, AP242 writer |
| `gates.py` | The gates on the file as read back, and the pass / fail list |
| `sweep.py` | Batch runner: one folder and one status per design |
| `occ_kit.py` | OpenCascade kit (strict reader, exact distances, STEP writer) |
| `selftest.py` | The whole route on a small analytic body, in under a minute |

How they fit together, for one face family:

```python
from oracle import connect
from solve import ray_root
import fit, assemble, gates
from brep import rect_face

c, o = connect({"a": "Body A", "all": "Blended Union"}, "work/probe")     # block ids of named variables
cache = fit.Cache("work/design1", stamp=params)                            # params read back from the notebook

def solve(pu, pv):                              # points [len(pu), len(pv), 3] where the field is zero
    O, D = ray_origins(pu, pv), ray_directions(pu, pv)                     # yours: from the layout
    return ray_root(lambda P: o("a", P), O, D, 0.0, reach, nscan=24, want=1)[0]

S, pu, pv, P, info = fit.refine(solve, pu0, pv0, lambda P: o("a", P), tol=0.005, name="SKIN", cache=cache)
face, dev = rect_face(S)                        # or make_face(S, [loop of Boundary]) for a trimmed face
```

The scripts know nothing about your part: ray origins, the layout and the boundary curves are the work of the job.

`scripts/occ_kit.py` is the same file in `ntop-implicit-to-cad` and `ntop-implicit-to-cad-live`. Change both copies together.

## Default acceptance criteria

Agree them with the receiver before the build and write them in the report.

| Check | Default |
|---|---|
| File, reader repair off | valid, declared number of solids, no free edge, expected face count, every face named |
| Same file, default reader | same counts |
| Edge and vertex tolerance | 0.01 mm at most; the header carries the measured value |
| CAD to model | 99 % of points within 0.02 mm, worst within 0.1 mm, worst point and its face reported |
| Model to CAD | 99.5 % of witness points within 0.05 mm, worst within 0.3 mm |
| Faces | none under 1 mm2 |
| Sweep | same face names, order and layers in every design |

## Sweeps, and running without supervision

Test on swept designs in the first hours, not at the end: a build tuned on the nominal design proves little. Keep
one folder per design with the file, the build record (parameters as read, layout facts, fit error per surface) and
the gates record, and give each design a status: `pass`, `gate_fail`, `layout`, `error`.

Once the build exists for a model and a kind of change, running it is a script: no judgement is needed for a design
that passes, and a design that does not pass says why. What still needs a person (or an assistant) is a failure of
a kind the script has never seen, a layout that no longer fits, and any change to the model's structure. Say this
to the user in those words. A passing file has been checked, not proven: a handful of designs is a small sample, so
before promising a parameter range, run a few dozen designs spread over it, and have the receiver open one file in
the target CAD system, because an import there is the one check this skill cannot run.

## Report

State per file how each face was obtained (exact, or solved and to what fit), the gates with their numbers, and
every zone that is less accurate, with its worst distance and the cause. Keep fidelity to the nTop body apart from
validity of the file. Report what the conversion showed about the notebook as well (a dimension that is not what
its input says, a blend that reaches further than expected, creases): fix those in the notebook, not in the CAD.
