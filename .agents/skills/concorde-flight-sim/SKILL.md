---
name: concorde-flight-sim
description: How to run and verify the 6-DOF rigid-body flight simulation of the Concorde in the command-line engine of Unlinked (take-off, landing, acceleration, circuit), for the aircraft as built and for a design of the study, and how its traces drive the animation. Use this for any request about flight dynamics, a trajectory, a take-off or landing run, traces for an animation or the flight viewer, or a change of a value of the simulation model.
metadata:
  release: external
---

# 6-DOF flight simulation

The model is a block diagram (`sim/model/concorde_6dof.mdl`) that runs in the command-line engine of Unlinked. It
gives the traces that drive the animation: position, attitude, nose droop, visor, gear, control surfaces, engine
setting, intake ramps, spill doors and nozzles. It is processor work: no GPU, no geometry model, no CFD solver.

Read first: `sim/README.md` (commands, scenarios, limits), `sim/MODEL_CONTRACT.md` (frames, signs, the trace file, the
equations), `sim/VALUES.md` (each value with its kind and source), `sim/verify/report.md` (checks against published
values).

## Commands

Run from the repository root.

```
uv run python sim/model/build_model.py                    # write the model file and its manifests
uv run python sim/run.py takeoff                          # one scenario of x_base -> sim/runs/takeoff/
uv run python sim/run.py landing --aircraft pick3_base    # a design of the study
uv run python sim/run.py all                              # takeoff, landing, accel, circuit
uv run python sim/tools/look.py sim/runs/takeoff 10       # table of a run at a 10 s interval
uv run python sim/verify/verify.py all                    # reference comparison, analytic cases, trace check, report
uv run python sim/run.py retrace                          # write trace.json again from raw.npz, no engine call
uv run python sim/tools/values_table.py                   # VALUES.md
```

One engine run takes 6 to 26 s. The reference comparison of one run takes 1.5 to 5 minutes. The engine is a local build
(path in `sim/README.md`); no server is used and nothing is uploaded.

## Method

- The model file is generated (`sim/model/build_model.py`). Change the generator or the values, then build again; do
  not edit the model file by hand.
- Every value has a kind: published, from the CFD or the design study tools, ESTIMATE or ASSUMED. `sim/VALUES.md` is
  generated from the same data. A new value gets its kind and source.
- Verification has three parts: an independent numpy reference that is compared with the engine at every step,
  analytic cases (atmosphere, a wind case, step halving), and a check of each trace file against the contract.
- The comparison with published values (speeds, distances, attitudes) is in `sim/verify/report.md`, with the known
  differences from the aircraft.
- `sim/run.py` moves an existing run folder to `sim/runs/_old/` before it writes the new one.

## Traces and the animation

`trace.json` of a run follows `sim/MODEL_CONTRACT.md`. The flight viewer meshes come from
`sim/tools/export_viewer_meshes.py`. With the nose down, the fixed roof ends at the plane of the windscreen panes in
every model of the aircraft (rule of the user): no pointed roof piece stands over the windscreen.

The flight viewer and the film use the revision they were made with. A new geometry revision does not change them until
the user asks.

## What to say with a result

- Which aircraft (`x_base` or a design), which scenario, and the values that are ESTIMATE or ASSUMED.
- What is not modelled (`sim/README.md` section 7) and the limits of the engine that the work found (section 9).
- Speeds, distances and heights for the user in knots, feet and nautical miles where the source uses them; the model
  and the trace files stay in SI units.
