---
name: concorde-scan-fitting
description: How to fit a part of the parametric model to the lidar scan of G-BOAD and how to measure the distance of the scan to a model (nTop or OpenVSP), without overfitting. Use this for every request such as "make the model closer to the scan", "why is the scan 10 mm off here", "fit the wing, fin, fuselage or nacelle again", "compare with the point cloud", "how good is the match", and before any statement on how well a revision matches the aircraft.
metadata:
  release: external
---

# Fit the model to the scan

The scan is the source of truth, and the result must still be proper geometry. A fit that follows scan noise, or one
scan that disagrees with the others, makes the model worse. Most of the work is to find out what the scan can
support.

## Data

- Scan work data: a folder outside the repository (`CONCORDE_SCAN_DIR`; the default is in `tools/scan/scanlib.py`).
  Not in git. Do not change the source files of the scan: `CLAUDE.md` names the folders that must not change.
- Pipeline of the clouds (`tools/scan/`): `read_scans.py` (per-scan files from the E57), `register.py` (model frame
  from the scan alone: symmetry plane, level crown line, nose apex), `classify_scans.py` (exterior scans),
  `zone_cloud.py` (voxel means of a box, each scan on its own, with the scan index `sid`), `junction.py cloud` and
  `forebody_cloud.py` (5 mm clouds).
- Keep the scans apart in each cloud. A scan with a bias can then be left out or weighted.
- Helpers: `tools/scan/scanlib.py` (clouds, registration, distance to the model with the exact gradient).

## What the scans disagree on

Read the section "Geometry" of `CLAUDE.md` for the full list. The main facts:

- Scan 8 lies about 50 mm low on the upper inner wing. Leave it out of fits there.
- The scans from above (5, 6, 7, 8) do not agree with the ground scans on the fuselage sides and the fin. Leave them
  out of fits of these parts, and say so.
- The port wing and the starboard wing differ. In a fit of both sides give each side the same weight.
- The elevons hang down. Aft of the hinge line (X 46.10 m) the scan is not the clean wing.
- Glass gives no points. Read a pane from its frame bars.
- Gear, doors, stairs, platforms and actuator fairings are in the cloud and not in the model.
- The aircraft was scanned on its gear. The flight shape is a separate table set (`_flight`).

## Method

1. **Measure first.** Run the distance of the scan to the current model by part and by zone
   (`tools/scan/compare.py <tag>`, deviation maps top, bottom, side, front). Find zones where both sides of the
   aircraft differ from the model in the same way: that is a matter of the model. A difference with opposite signs
   on the two sides is a matter of the scan or of the registration.
2. **Find the cause in the parameterization.** Ask what the model cannot do there (one thickness form for the whole
   span, half ellipses, one thickness ratio along the fin). Add the smallest freedom that removes the cause.
3. **Split the distance before a closer fit is promised.** For a symmetric model, the cell mean of the two sides is the
   best possible surface. `symmetric_floor` = median distance of the points to that mean (no symmetric model gets
   below it). `model_form` = median distance of that mean to the model (the part a fit can remove). The check tool of
   the wing writes both (`tools/scan/wing_sections_check.py`, record key `split_of_the_distance`).
4. **Fit with a fairness penalty.** Least squares on the guide control values, with penalties on the second difference
   along the guide. Weight each side equally. Hold the zones the scan does not show (under the wing, in the nacelle
   box, at the junction) at the old values with a decay over a few metres.
5. **Set the penalty by measurement, not by taste.** Two tests, both necessary:
   - Fit one side and test on the other side (`wing_sections_fit.py --cv`). A shape that a weaker penalty follows
     and that is on both sides is real.
   - Evaluate the real model surface and compare its second derivative along the span and along the chord with the
     revision before (99 percent level and rms). It must not rise. A fit that passes the first test can still fail
     this one.
6. **Check on the real field.** A fit is linear and takes one part alone. Evaluate the built revision with the real
   field, on the same points for every model that is compared.
7. **Check the neighbours.** Fuselage, fin and nacelle points must keep their distance. A change of the wing lower
   surface at the nacelle lip point moves the nacelle: correct `NAC_DIVERTER_GAP` so that the nacelle stays.
8. **Check a junction change against cross-sections of the 5 mm cloud** before it goes into a revision
   (`CONCORDE_TABLES=tables_v<n>.json uv run --with matplotlib --with scikit-image python tools/scan/junction.py sections v<n>`).
9. **Look at pictures at true aspect ratio.** Sections, waterlines and maps. State each exaggeration.

## Tools by zone

| Zone | Fit | Check |
|---|---|---|
| Whole aircraft | | `tools/scan/compare.py`, `compare_points.py`, `outside_tolerance.py` |
| Wing sections | `wing_sections_fit.py` | `wing_sections_check.py eval`, `report`, `sections` |
| Wing root, junction | `fit_root.py`, `junction.py` | `junction.py sections` |
| Wing trailing edge, elevons | `detail_wing_te.py` (rigid part with a straight hinge) | `aft.py` |
| Forebody | `forebody_fit.py`, `forebody_details.py`, `flank_fit.py`, `visor_side_pane.py` | `forebody_check.py`, `visor_sections.py` |
| Fuselage aft of the forebody | `midbody_fit.py` | `v14_sections.py`, `lower_body_cloud.py`, `keel_check.py` |
| Fin | `fin_edges.py`, `fin_fit.py` | `fin_check.py` |
| Nacelle box and walls | `nacelle_fit.py`, `nacelle_wall.py` | `nacelle_wall.py check`, `nacelle_sections.py` |
| Nozzle section | `nozzle_cloud.py` | `detail_nozzle_model.py` |
| Guides of any revision | | `fairness.py dump`, `fairness.py report <new> <old>` |

Each tool states its command and its outputs in its first lines. Records and pictures go to `reference/scan/`.

## Example: the wing of v17 and v18

```
CONCORDE_TABLES=tables_v17.json uv run python tools/scan/wing_sections_check.py eval
uv run --with matplotlib python tools/scan/wing_sections_fit.py --base tables_v17.json --tag v18 --nc 15 --nt 15 --side-trend --wing-only --y-in 1.5 --y-hold 1.3 --w-box 0.3 --box-from 1.0 --w-gear 0 --lyc 1 --lyt 1 --ls 0.2
uv run python tools/build_v18.py
CONCORDE_TABLES=tables_v18.json uv run python tools/scan/wing_sections_check.py eval
uv run --with open3d --with trimesh --with matplotlib python tools/scan/wing_sections_check.py report v16b v18 --vsp --also v17
uv run --with matplotlib python tools/scan/wing_sections_check.py sections v16b v18
CONCORDE_TABLES=tables_v18.json uv run --with matplotlib python tools/scan/compare.py v18
```

What this case showed: the fixed wing went from a median of 8.1 mm (v16b) to 4.5 mm (v18), and 3.4 mm is the lowest
value that the scan allows for a model with two equal wings. The text of `tools/build_v18.py` holds the run order,
the results and the checks.

## Lessons

- A statistic of the whole cloud includes the scans with a bias and the parts that the model does not have. State what
  is in it.
- Do not lower a penalty to gain tenths of a millimetre.
- A straight edge of the aircraft is one line through all readings, not a guide through each reading.
- Refine a B-spline (more control values) in the tables before a change of the model code: the refined spline is
  the same curve, so the model hash stays.
- `tools/scan/fairness.py` compares guides by name. After a change of the number of control values it does not compare
  like with like: use the surface numbers.
- An evaluation of 5 million points takes about 18 s on the GPU. Cache distances with the tag of the tables.
- State the limit of the fit in the result: what the scan does not show, which scans were left out, which values are
  assumed.
