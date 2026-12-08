---
name: concorde-geometry-revision
description: How to make, record and check a new geometry revision of the Concorde model (v1 to v18 so far): table files for the ground shape and the 1 g flight shape, the build script, the record, the checks, and what must be said about a test revision. Use this whenever a change of the shape is asked for ("update a v19", "new revision", "tune the model", "change the nacelle", "make it match"), and before any edit of a table file in model/data.
metadata:
  release: external
---

# Make a geometry revision

A revision is a pair of table files in `model/data`: `tables_v<n>.json` (ground shape, as scanned) and
`tables_v<n>_flight.json` (1 g flight shape). The model code is the same for all revisions.

Rules that do not bend:

- A geometry change makes a new revision. Do not change a revision that CFD, a body, a notebook or a render already
  used. v1 (`tables.json`) stays bit-identical.
- A new revision is a test revision until the user decides that it becomes the geometry of record. Ask; do not assume.
- A new revision does not by itself start CFD runs, bodies, notebooks or renders.
- A scratch body for a test (a faired crown, a knife-edge mesh variant) is not a revision. Name it as a scratch body.

## Steps

1. **Name the base and the reason.** The base is the revision that the new one starts from. Quote the request of the
   user and the date in the build script and in `CLAUDE.md`.
2. **Make the readings or the fit** (skill `concorde-scan-fitting`). The fit writes a record file in `reference/scan/`
   that is in git. The build script reads this record, not the scan cloud, so that the revision can be built again
   without the scan.
3. **Write `tools/build_v<n>.py`.** Follow `tools/build_v14.py` or `tools/build_v18.py`:
   - The first lines give the run order of all commands.
   - Then the reason, and a list "What changes against v<n-1>" by table name.
   - The script loads the base tables, changes the named tables, writes both table files and the record
     `reference/scan/build_v<n>.json`.
   - The same change goes into the ground shape and the flight shape, unless the change is a flight-shape reading.
   - New tables carry their source text. A value without a source is marked ASSUMED.
4. **Prefer a table change to a code change.** If the model code must change, follow "When the model code must change"
   in the skill `concorde-implicit-model`, and run `uv run python tools/check_revisions.py`.
5. **Run the checks** (table below) and put the numbers into the text of the build script.
6. **Record the state** in `CLAUDE.md` (section "Geometry"): what the revision is, the request, tables, tools, the
   numbers, what was held, and a sentence "No CFD body, no render body and no notebook of v<n> exist" as far as it is
   true. Add the row to the revision table of `README.md` section 9 when the revision goes to `main`.
7. **Report** with the same points for all models, the limit that the data sets, and what is not done.

## Checks

| Check | Command | Passes when |
|---|---|---|
| Older revisions unchanged (after a code change) | `uv run python tools/check_revisions.py` | Every older table file is bit-identical |
| Distance to the scan by part | `CONCORDE_TABLES=tables_v<n>.json uv run --with matplotlib python tools/scan/compare.py v<n>` | The changed part is closer; the other parts are equal within noise |
| Fair guides | `CONCORDE_TABLES=... uv run python tools/scan/fairness.py dump v<n>`, then `report v<n> v<old>` | Second derivative and sign changes not above the base |
| Where two revisions differ | `uv run --with matplotlib python tools/revision_delta.py tables_v<old>_flight.json tables_v<n>_flight.json` | Only the intended zone moves |
| Junction | `tools/scan/junction.py sections v<n>` | Sections follow the 5 mm cloud, no bulge at the wing apex and at the root trailing edge |
| Edge beads, tips | `tools/check_beads.py`, `tools/check_tips.py` | No knife edge, full round at the tips. These two tools compare fixed revisions and write tracked reports again: for another revision take the numbers from section grids and say so |
| Nacelle under the wing | field values at the lip, `tools/scan/detail_nozzle_model.py` | No roof above the wing, the gap as intended |
| Model against photographs | `tools/detail/photo_forebody.py`, `tools/detail/air_sideview.py` | A check, not a source of dimensions |

## What depends on a revision

State for each item whether it exists for the new revision.

| Item | Made by | Skill |
|---|---|---|
| CFD body `cfd/bodies/v<n>` (flight shape, 50 mm) | `export_body` of `cfd/common.py` | `concorde-bodies-and-meshes` |
| Render body `cfd/bodies/v<n>s`, render nacelle `v<n>_nac` | `tools/render_body_sharp.py`, `tools/nacelle_render_mesh.py` | `concorde-bodies-and-meshes` |
| nTop notebooks | `tools/build_native.py` | `concorde-native-notebook` |
| Force runs and the table against published values | `cfd/run_local.py`, `cfd/production.py` | `concorde-styx-cfd` |
| Final scenes and stills | `render/record_scene.py` | `concorde-renders` |
| Design study base | `mdao/flex_v<n>.py` | `concorde-design-study` |
| Paper, film, flight viewer | | They stay on the revision they were made with until the user asks |

## Kinds of revision in the history

Use these as patterns (`CLAUDE.md` and `README.md` section 9 give the detail).

- Scan fit of a zone: v5 (junction), v11 (keel), v12 and v13 (forebody), v14 (fuselage, fin, nacelle box), v15 (nacelle
  walls, fin edges), v17 and v18 (wing sections).
- Proper geometry in place of readings: v3 (fair guides), v7 and v9 (straight trailing edges), v10 (flat visor).
- Edge rules: v4 (bead), v10 (tip round).
- Calibration to a published value, not a scan reading: v16 (`ELEVON_NEUTRAL_DEG`). Say so wherever its values are
  compared with the published trim values.
- Photograph reading of the flight shape: v16b (leading edge droop). The ground shape does not change.

## Report of a revision

- Give the conclusion in plain words first, then the quantity, the value, the unit and the place.
- Same scan points for all models. State which scans are left out.
- State the smallest value that the data allows when the request was "exact" or "perfect".
- List what was not run, with the reason.
- Units for the user: inches and feet. The records stay in millimetres and metres.
