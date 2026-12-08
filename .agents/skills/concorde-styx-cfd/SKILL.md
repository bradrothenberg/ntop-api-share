---
name: concorde-styx-cfd
description: How to run and report Styx compressible CFD (styx_cs, a research solver) on a Concorde body: settings by Mach regime, reference values, local runs on the workstation GPU, the GCP queue, the GB300, post-processing, and the table against the published production values. Use this for any request to run, repeat, post-process or compare aerodynamic analysis of the Concorde ("run v14 at Mach 2", "lift at low speed", "aerodynamic centre", "trim drag", "compare with the published values", "why is CL low"), and before a force number is quoted.
metadata:
  release: external
---

# Styx CFD on the Concorde

`styx_cs` is the compressible research application of Styx (hybrid lattice Boltzmann method on a multi-level Cartesian
grid). It is not production Styx: label each result that way. It reads the closed STL of a body. Do not change the
Styx repository; a patch goes into a build copy.

The full record is `cfd/README.md` (settings in section 1, commands in section 10, runs by revision in sections 12 to
12h). Read the section of the revision before a new run: it says what exists.

## Before a run

- A new geometry revision does not by itself start new runs. Run what the user asked for.
- Flight conditions use the 1 g flight shape: `CONCORDE_TABLES=tables_v<n>_flight.json`.
- The body must exist with the current model hash (skill `concorde-bodies-and-meshes`). A 50 mm body has no nose strake.
- State the elevon angle of each run. It is a control setting of the flight condition (`CONCORDE_ELEVON_DEG`, and the
  table `ELEVON_NEUTRAL_DEG` of v16 and later).
- The workstation has one GPU: one job at a time, and no run during a local render.

## Settings (`cfd/common.py`)

| Regime | Mach | Solver options | Wall | Flow times |
|---|---|---|---|---|
| Subsonic and transonic (Mach below 1.2) | 0.25, 0.5, 0.95 | `theta=0.025 filter=0.15 sa=1 wf=1` | Wall function, Spalart-Allmaras | 16 to 20 |
| Supersonic | 1.35, 2.0, 2.2 | `theta=0.15 filter=0.5 sa=0 wf=0 slip=1` | Slip wall: pressure forces only | 6 to 8 |

- Half model. Grid: 7 levels, finest cell 0.05 m, 12.4 million cells.
- Reference values: area 358.25 m2, length c0 27.66 m. Check the moment point of the section you compare with
  (`cfd/README.md` sections 1 and 12 give different points for the first runs and the later runs).
- Use one setting per regime for every case of that regime. A change of a solver option is a study of its own.

## Local run and post-processing

```
CONCORDE_TABLES=tables_v14_flight.json uv run python cfd/run_local.py --tag v14 --mach 2.0 --alpha 4 --dx 0.05
uv run python cfd/post.py
CONCORDE_TABLES=tables_v14_flight.json uv run python cfd/compare.py --tag v14 --dx 0.05
uv run python cfd/compare_stability.py --tag v14 --dx 0.05
uv run python cfd/production.py --tag v14 --dx 0.05
```

- Run folder: `cfd/runs/<run name>/` with `run.json` (the full command line), `summary.json`, `history.csv`,
  `console.log`. These small records are in git; fields are not.
- Wall time on the workstation GPU: about 200 s for a supersonic case, 1000 to 2800 s below Mach 1.
- `--cuts` adds pressure and Mach planes. `--extra key=value` passes solver options.
- Do not run `cfd/shocks.py` for a new tag: it writes `shocks.json` of v1.
- Pictures of one run: `cfd/surface.py <run>`, `cfd/planes.py cfd/runs/<run>`.

## Other machines

| Machine | Use | How |
|---|---|---|
| GCP CFD VM (two A100) | Batches of the first revisions | `cfd/make_queue.py`, `bash cfd/gcp/drive_batch.sh <batch>`; runbook `cfd/gcp/README.md` |
| GB300 (shared Windows ARM64 machine) | Subsonic and transonic runs, large grids, runs with nacelles | Worker scripts `cfd/queue/v16n/run_cases.ps1`, `mdao/styx/run_cases.ps1` |

The GB300 build and the workstation build give the same forces to nine digits, so their runs can be compared. A run
with `refine_box` needs `styx_cs_rb.exe`; check for the line `refinement box:` in its console log, because the first
build ignores the option without a message (`cfd/styx_win/README.md`). See the skill `concorde-remote-machines`.

## The comparison with published values

G-BOAD is a production aircraft. Compare CFD on the scan geometry with the published production values in one table:
`cfd/production.py`, `cfd/results/production_<tag>.json`. For each row:

- Show the CFD value, the published value, the difference and the percent difference.
- State what is not like with like: revision, nacelles (the force body has none), Reynolds number, rigid or flexible,
  wind tunnel or flight, elevon angle, grid.
- A value that was used to tune the model (the neutral elevon angle of v16 against the Mach 2 trim point) is not an
  independent check. Say so.

## What the results can and cannot show

- Supersonic lift and moment are stable: at Mach 2 the lift changes by 1 percent between cells of 0.12 m and 0.08 m, and
  FUN3D (Euler) agrees within 0.0006 in CL and 0.0004 in Cm.
- Supersonic drag with slip walls is pressure drag only. Say it beside each number. Treat it as known to about 5 counts.
- Subsonic and transonic lift is not grid converged at 0.05 m: the leading-edge radius is far below the cell size, and
  vortex lift is low. Do not present these as converged values. A body-fitted RANS run (skill `concorde-fun3d-rans`)
  is the check.
- A difference of a few counts between two revisions on the same grid and settings is meaningful; the same difference
  between two grids or two solvers is not.
- Trim drag needs differences of a few counts: several incidences and elevon angles on one grid, with a quadratic fit.
- Camber amplitude shows in Cm0 and hardly in the aerodynamic centre.
- Do not set a Mach number from a wave angle on a coarse grid: the computed front of a weak wave leads.

## Special analyses

| Analysis | Where |
|---|---|
| Aerodynamic centre, static margin, trim drag | `cfd/compare_stability.py`, `cfd/README.md` section 4 |
| Aerodynamic centre near Mach 1 | `cfd/ac_transonic.py`, section 12g |
| Forebody waves at Mach 1.35 | `cfd/forebody_waves.py` |
| Plan-view schlieren against the film frame | `cfd/schlieren/README.md` |
| Low-speed vortices, approach configuration (Styx only: nose down, visor retracted, gear down) | `cfd/vortex_overlay.py`, `cfd/vortex_fig.py` |
| Effect of the nacelles | `cfd/nacelle_increment.py`, `cfd/nacelle_post.py` |
| OpenVSP body and VSPAERO against Styx | `cfd/VSP_AERO.md` |

An overlay of CFD on a reference picture of unknown source states on the picture that the source and the conditions
are not known, and how the scale or the camera was set. These pictures are for the film only.

## Report of a run set

- A table with run name, Mach, angle, cells, CL, CD, Cm, time and machine, and the difference to the revision before.
- Which force sum the values are (`cfd/README.md` names it for each table).
- The state: how many runs ended, which did not, and what was not repeated.
- Check each log for the full number of flow times before a value goes into a table.
