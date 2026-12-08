---
name: concorde-design-study
description: How the design study on the parametric Concorde model works (variants as table sets, 16 design variables, fast low-fidelity tools corrected with Styx runs, design of experiments, network model, optimizer in two rounds, chosen designs, renders and report page). Use this for any request to vary the aircraft ("128 seats", "more aspect ratio", "smaller nacelles", "optimize for another mission", "flex the model"), to add a design variable, to run or extend the study, or to explain its results and limits.
metadata:
  release: external
---

# Design study

The study asks what the Concorde would be for other missions. Full record: `mdao/README.md` (run order, rules),
`mdao/PARAMS_V15.md` (the design-variable layer on v15), `mdao/RENDER_NOTES.md` (pictures of the designs).

All results are concept-level estimates. The Styx runs use `styx_cs`, a research solver, not production Styx. Say
both with each result.

## How a design is made

- A design is a table set under `model/data/mdao/`, made by `mdao/variant.py` from a base table set and the values of
  the design variables (`mdao/params.py`). It is not a geometry revision. Its CFD body is `cfd/bodies/mdao_*`.
- The record tables of the base stay as fitted. A design changes few numbers of a smooth function of each guide
  (`mdao/reduced.py`), so a variant keeps the fairness of the base.
- `mdao/variant.py` gives each variant a set of checks: for example `nacelle_under_wing` (the nacelle lip must stay
  behind the wing leading edge with a margin). A scale of the nacelle of 1.10 fails this check on v16b; say when a
  requested value fails. `mdao/check_variant.py` tests the builder itself on the base design and on extreme designs.
- Coefficients of every design are on the reference values of the base aircraft, so designs can be compared.
- Base table sets by revision: `mdao/flex_v14.py`, `mdao/flex_v15.py`. State the base of each result.

## Run order

The table in `mdao/README.md` has each command. In short:

1. Check the variant builder and the fast tools: `uv run python mdao/check_variant.py`, `uv run python mdao/check_lofi.py`.
2. Design of experiments with the fast tools: `uv run python mdao/doe.py run --n 65536 --procs 52 --tag doe`.
3. Styx set: `uv run python mdao/styx_set.py select`, `bodies`, `cases`; runs on the GB300; `mdao/styx_fetch.py`;
   `styx_set.py collect`.
4. Correct the fast tools with the Styx set: `uv run python mdao/correlate.py fit`.
5. Calibrate on the published Concorde: `uv run python mdao/calibrate.py`.
6. Missions on the sample, network model, optimizer: `mdao/doe.py missions`, `mdao/surrogate.py train`, `mdao/optimize.py run`.
7. Styx check of the optimizer designs (`styx_set.py infill 1`), then the second round (`bash mdao/round2.sh fit`, `missions`, `grid`).
8. Chosen designs, charts, clips: `mdao/picks.py`, `mdao/galaxy.py`, `mdao/spin.py`.
9. Renders and report page: `mdao/render_variant.py body`, `scene`; `bash render/queue_mdao_local.sh stills ...`;
   `uv run python mdao/report/build.py`.

Each step reads the file of the step before it. After a change of the Styx set, run `correlate.py fit`, then
`calibrate.py`, then `doe.py missions` and the optimizer again.

## Why two rounds

An optimizer finds the designs where the correction model errs in its favour. The Styx check of the chosen designs of
round 1 showed this. So the optimizer designs of round 1 go into the fit of the correction, and round 2 repeats the
calibration, the missions and the optimizer. The designs of round 2 run in Styx as a check only.

General form of the lesson: check the designs that an optimizer picks with the better tool, and put those checks into
the fit before the result is trusted.

## Rules of the study

- The Styx set is wing, body and fin without nacelles, Euler with a slip wall, Mach 2.0, three angles, cells of 0.05 m.
  Some designs are held out of the fit as a test.
- Drag terms of the correction are fitted at the lift coefficients where the mission model reads the drag.
- The optimizer holds the variables whose effect comes from ASSUMED sensitivities only (wing nose radius, edge bead,
  intake lip radius).
- ASSUMED items are named in `mdao/aircraft.py` and `mdao/evaluate.py` (weight groups, thrust margins, reserve rule,
  loss terms). The published Concorde values in `aircraft.PUB` come from general references: check them before a paper.
- The numbers of the report page come from the result files. Read the findings text of `mdao/report/build.py` against
  the tables after each new run.

## A single design change (flex test)

For one change on a revision without the full study, write the table set with `mdao/variant.py` on that base. The
table sets `model/data/mdao/vf_*.json` are examples on `tables_v16b.json` (128 seats, aspect ratio 1.2, nacelle scale
0.88); `tools/vsp/flex/ntop_cases.py` adds a fuller cabin section with one number on the guide `FUS_PU`. Then mesh and
measure the design (`tools/vsp/flex/ntop_mesh.py`, `ntop_curves.py`, `ntop_metrics.py`). Check the curvature of the
changed guides against the base: a stretch must not make the body less smooth.

## Gradients

- The gradient of the field in space is exact (`fieldlab.gradient`) and is used for scan distances.
- The gradient of a scalar with respect to all guide control values is one reverse pass (test tool
  `tools/vsp/flex/gradients.py guides`), checked against central differences.
- The study variables pass through NumPy and SciPy code and need a central difference of the field. Steps of 0.1 and
  0.05 percent agree; steps of 1 percent do not at thin edges.

## Pictures of designs

A design of the study carries the livery style `speedwing`; the Concorde as built (tag `x_base`) carries `gboad`. Put the
same shot of all designs on one sheet to one scale (`mdao/render_sheet.py`). A flip clip shows computed states in
turn, not a continuous change: say so.

## Before a design is shown

- Show plan views of the design beside the base aircraft, to one scale, before detailed work.
- State which variables changed and by how much, the base revision, which tool gave each number (fast tool, corrected
  tool, Styx), and what is ASSUMED.
- Dimensions for the user in feet, inches and square feet.
