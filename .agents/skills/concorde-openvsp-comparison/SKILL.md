---
name: concorde-openvsp-comparison
description: How the OpenVSP models of the Concorde are built (one from sections of the nTop model, one fitted to the scan with native parameters only), how both tools are compared with the scan and with each other (points, smoothness, fillets, nacelles, design changes, gradients), and what was learned about the OpenVSP script API. Use this for any request that names OpenVSP, VSP, VSPAERO or a .vsp3 file, asks "which tool is better", asks for a model "from scratch from the data", or wants to rebuild or update the two comparison reports.
metadata:
  release: external
---

# OpenVSP models and the comparison with nTop

Record: `tools/vsp/README.md` (run order, script notes), the reports `reports/openvsp_comparison` and
`reports/ntop_vs_openvsp`, and `cfd/VSP_AERO.md` (aerodynamic comparison). Work data is in `.local/vsp` (not in git).

An OpenVSP model here is a comparison object. It is not a geometry revision.

## The two OpenVSP models

| Model | Made from | Tools | What it is |
|---|---|---|---|
| Build 4 | Sections of the nTop implicit model (v16b) | `tools/vsp/sample_model.py`, `tools/vsp/build_vsp.py --file-sections --engines` | Fuselage as file sections (fixed point loops), wing, fin, engine bodies with real ducts. It samples the nTop shape, so it has many fixed points |
| Model from the scan | The scan clouds only; it does not read the nTop model | `tools/vsp/scratch/body_fit.py`, `wing_fit.py`, `build_scratch.py` | Native parameters only: super-ellipse fuselage stations, CST airfoils at 12 wing stations, a closed nacelle box. No fixed points |

Build and compare (from the repository root):

```
CONCORDE_TABLES=tables_v16b.json FIELDLAB_DEVICE=cpu uv run --with scikit-image python tools/vsp/sample_model.py --fuselage-file --nacelle-engines
uv run --no-project --with numpy python tools/vsp/build_vsp.py --file-sections --engines
VSP_UNITS=english CONCORDE_TABLES=tables_v16b.json uv run --with open3d --with trimesh --with matplotlib --with scikit-image --with scipy python tools/vsp/compare_vsp.py v16b
uv run --no-project python reports/ntop_vs_openvsp/build.py
```

The comparison needs the scan cache of `tools/scan/compare.py v16b`. Do not run the model steps during a local render.

## How to compare two geometry tools fairly

- Same scan points for both models, the same scans left out, the same distance measure. State the points and the limit.
- Give the median and a high level (95 percent), not the median alone: two models with the same median can differ a lot
  in their large errors.
- Count what defines each model: parameter values, table values and fixed points apart. A model that stores a shape in
  point loops is accurate and hard to vary.
- Test a design change in both tools with the same definition (seats, aspect ratio, nacelle scale, cabin fullness), and
  measure what follows the rule and what does not (belly fairing, engine roof, junction).
- Measure smoothness on the surface (curvature of the upper centre line before and after a stretch), not from the
  continuity class alone. Both tools keep slope and curvature continuous by construction; neither guarantees a fair
  curve.
- When the comparison finds the other tool closer somewhere, find the cause in the parameterization and say it. Here
  the cause was three fixed thickness forms for the whole span against a free section form at each station; test
  revisions v17 and v18 removed it (skill `concorde-scan-fitting`).
- State who made both models and which values are assumed where the scan has no points.

## Findings so far

Take the numbers from `reports/ntop_vs_openvsp/data/` and `reports/openvsp_comparison/data/`; they change with the
revision. The stable findings:

- OpenVSP 3.43.0 has no fillet or blend between two components. The nTop junction fillet comes from tables and moves
  with the wing.
- A file section is a curve through its points with continuous slope. A rule script places parts, but shape that is
  stored in point loops does not follow.
- The nTop nacelle is a solid with ducts, ramps and lips from tables. The nacelle of the model from the scan is a
  closed box.
- Gradients: the nTop field has an exact gradient in space and one reverse pass gives the gradient for all guide
  control values (`tools/vsp/flex/gradients.py`). OpenVSP 3.43.0 has no derivative call; a finite difference moves only
  the component that owns the parameter.
- The reports compare v16b. Check `CLAUDE.md` for whether a later revision is in them before a number is quoted.

## Aerodynamic comparison

`tools/vsp/aero/union_body.py` makes the body `vsp16b` (union of fuselage, wing and fin with the Manifold library) for
Styx. `tools/vsp/aero/run_vspaero.py geom | run <configuration> <Mach> | collect` runs the VSPAERO vortex lattice with the
reference values of the Styx runs. Results and limits: `cfd/VSP_AERO.md`. A vortex lattice has no vortex lift: the
low-speed lift at high angle is low, and at Mach 2 the run with fuselage and fin did not converge.

## OpenVSP script notes (3.43.0)

The full list is at the end of `tools/vsp/README.md`. The ones that cost the most time:

- A new fuselage sets the skin angle to 0 at each station, and the body is wavy. `ResetXSecSkinParms( xsec )` then
  `SetXSecContinuity( xsec, 2 )` give a smooth skin.
- A file section loop starts on the +y side and goes down first. Order the points by a walk along the contour, not by
  angle.
- A body with an open duct is a fuselage with free section order (`OrderPolicy` 2) and no end caps: sections go aft on
  the outside and come forward inside the duct.
- Station positions of a fuselage are limited by their neighbours of the last `Update()`: set `OrderPolicy` 2 and set
  the positions twice.
- A CST airfoil forces the first lower coefficient to minus the first upper one unless `ContLERad` is 0. With the
  switch on, a drooped leading edge comes out wrong.
- `TotalSpan` and `TotalChord` scale a wing and keep the sweep angles.
- `CompGeom` gave no result on this model. A union of the exported component STL files with the Manifold library takes
  less than a second.
- `VSPAEROComputeGeometry` must run before `VSPAEROSweep`. The wave drag coefficient is on the `Sref` of the container
  `WaveDragSettings` (default 100), not on the VSPAERO reference area.

## Report pages

`reports/ntop_vs_openvsp/build.py` writes `index.html` from the numbers in `data/` and the pictures in `img/`. Figures:
`tools/vsp/flex/figs.py plans | views | movie | curvature | junction | nacelle | fullness | counts`,
`tools/vsp/scratch/report_figs.py metrics | plans | under | curvature | section`. Style and wording: skill
`concorde-paper-film-reports`.

A file from another person (for example a `.vsp3` from a web page) is not downloaded without the request of the user;
ask for the path.
