---
name: concorde-start-here
description: Map of the Concorde project (parametric nTop implicit model fitted to the lidar scan of G-BOAD, CFD, renders, design study, AIAA paper). Read this first for any task in this repository, also when the request is short ("make the wing closer", "run v14 at Mach 2", "new picture", "update the report"). It gives the frame and units, the revision scheme, which skill covers which task, and the rules that apply to every task.
metadata:
  release: external
---

# Concorde project: start here

This repository holds a parametric model of the production Concorde as nTop implicit fields, fitted to a lidar scan of
the aircraft G-BOAD, with CFD (Styx, FUN3D), renders, a design study, a film and an AIAA paper.

`CLAUDE.md` in the repository root holds the binding rules of the user and the state of each revision. Read it before
work. Where a skill and `CLAUDE.md` differ, `CLAUDE.md` is correct: the skills give the method, `CLAUDE.md` gives the
current state.

## Frame and units

- Model units are metres. X runs aft from the nose apex, Y to starboard, Z up from the nose apex. Fields are negative inside.
- The tools and the result files stay in metres. What the user reads (reports, messages, captions) is in US customary
  units: span and stations in feet, small dimensions in inches, areas in square feet (skill `aircraft-units`).
- Reference values of the coefficients: area 358.25 m2, chord c0 27.66 m (`cfd/common.py`).

## Which skill for which task

| Task | Skill |
|---|---|
| How the implicit model is built, where a table or a guide comes from | `concorde-implicit-model` |
| Fit a part of the model to the scan, measure the distance of the scan to a model | `concorde-scan-fitting` |
| Make a new geometry revision (tables, records, checks) | `concorde-geometry-revision` |
| Export a CFD body, a render body or an nTop mesh | `concorde-bodies-and-meshes` |
| Run Styx, post-process, compare with published values | `concorde-styx-cfd` |
| Body-fitted RANS or Euler with FUN3D and AFLR3 | `concorde-fun3d-rans` |
| Work on the GCP VMs, the GB300 or SPARK | `concorde-remote-machines` |
| nTop notebooks of a revision, nTop screenshots | `concorde-native-notebook` |
| Beauty renders, flow renders, the headline picture | `concorde-renders` |
| Kit setup, clips, turns, frames to video, Kit problems | `concorde-omniverse-video` |
| The field construction movie, a new cut or a new scene of it | `concorde-field-movie` |
| Design of experiments, optimizer, variants of the aircraft | `concorde-design-study` |
| OpenVSP models and the nTop against OpenVSP reports | `concorde-openvsp-comparison` |
| AIAA paper, film, report pages and PDFs | `concorde-paper-film-reports` |
| 6-DOF flight simulation | `concorde-flight-sim` |

General skills that this work uses are in the same folder: `aircraft-units`, `ntop-writing-style`, `ntop-docs-v1`,
`ntop-design-v1`, `ntop-automate`, `aflr3-mesh-generator`, `fun3d-cfd-runner` (see `.claude/skills/README.md`).

## Where things are

| Path | Content |
|---|---|
| `model/` | Field graphs (`concorde.py`, `nacelle.py`), the field library (`fieldlab.py`, `shapes.py`), tables in `model/data/` |
| `tools/` | Revision builds (`build_v<n>.py`), checks, meshing, notebook build; `tools/scan/` scan fits and checks; `tools/vsp/` OpenVSP |
| `reference/` | Digests of each source; `reference/scan/` records and pictures of each fit and check |
| `cfd/` | Styx cases, results, FUN3D (`cfd/fun3d/`), GCP runbook (`cfd/gcp/`), inputs (`cfd/inputs/`) |
| `native/` | nTop notebooks and their checks |
| `render/`, `film/` | Omniverse renders, films |
| `mdao/` | Design study |
| `AIAA/`, `report/`, `reports/` | Paper, PDFs and report pages |
| `sim/` | Flight simulation |
| `.local/` | Work data that is not in git (in a worktree: also in the main checkout) |

Scan work data is outside the repository (`CONCORDE_SCAN_DIR`; the default is in `tools/scan/scanlib.py`).

## Rules for every task

These are the rules that are broken most easily. The full list is in `CLAUDE.md`.

1. The scan is the source of truth for geometry. Do not overfit it: guide curves stay fair, a straight edge of the
   aircraft is a straight line in the model.
2. A geometry change makes a new revision. Do not change a revision that CFD already used. Older revisions stay
   bit-identical (`tools/check_revisions.py`).
3. A test revision does not become the geometry of record without a decision of the user. A new revision does not by
   itself start new CFD runs, bodies, notebooks or renders.
4. Use `uv run` for all Python. Bare `python` can hang in Git Bash on the workstation.
5. The workstation has one GPU. Do not run a model evaluation or a mesh export during a local render. A model
   evaluation can run on the processor with `FIELDLAB_DEVICE=cpu`.
6. Commit and push only when the user asks. Do not merge a pull request, do not turn on auto-merge, do not make the
   repository public.
7. Do not run `git stash` or other commands that rewrite the working tree: batch drivers write log files in it.
8. Do not change the Styx repository or the source files of the scan (`CLAUDE.md` names the folders).
9. Mark a value that no source gives as ASSUMED, in the table or the code and in the text that shows it.
10. Compare like with like. State for each row of a comparison what differs (geometry revision, grid, solver, Reynolds
    number, configuration).
11. Reports follow ASD-STE100: simple words, no emojis, no em dashes. Charts of length against length have equal axis
    scales. Each line and marker has a legend key.

## How to work

- Before a tool is written, read what exists: `tools/scan/` has more than 60 fit and check tools, and each one states
  its command in its first lines.
- Each record file (`reference/scan/*.json`, `cfd/results/*.json`) is the source of the numbers. No number is typed
  into a report by hand.
- Write what is not done and what is not verified beside each result. The user reads this first.
- After work that changes the state of a revision, add the state to `CLAUDE.md` (what it is, tools, numbers, what does
  not exist for it).
- Patch scripts go into files. Long `python -c` strings and here-documents with quotes fail in the shell of the workstation.
  The source files have CRLF line ends: a patch script must keep them.
