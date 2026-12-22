# Concorde case: files, evidence and replay

Resolve filenames below against the project root containing `AGENTS.md`, `reduce_e57.py`, and `rebuild_bea_package.py`. This reference is project-specific; do not apply its crop, transform, counts or bounds to another aircraft without inspection. If this skill is copied elsewhere, locate the project or use the main workflow with the available artifacts. Do not assume the scripts travel with the skill.

## Tested environment and current files

- Project: `<OneDrive folder>/Desktop/Brad-ian`.
- API build: `<OneDrive folder>/BUILDS/Notebook API Build 0910/nTop-turbo-prchecks-windows-42926/ntop.exe`.
- Local API docs and modeling skill: `<work folder>/Notebook API Demos 9-10-26/README.md` and `.claude/skills/ntop-modeling/SKILL.md` beneath that folder. Consult them when available; this skill does not require reinstalling that skill.
- Preserve `wing test LT.e57` and `Concorde Wing And Fuse Nacelle 11 - 20260419.ntop`.
- Final workbench: `output/Concorde_BEA_Wing_and_Scan.ntop`, one editable wing body plus 976 embedded aligned points.
- Reusable block: `output/Concorde_BEA_Wing_Block.ntop`, 16 notebook inputs and one implicit output.
- Guides: `output/Concorde_BEA_Wing_Guide.html`, `output/Concorde_Planform_Report.html`; full history in root `AGENTS.md` and `README.md`.

The user closed this task's API session on 2026-09-14. Read `output/ntop_closeout.json` for the saved checkpoint. Do not reuse historical PIDs or assume a live console.

## Extraction and selection

The 1.55 GB E57 contains 31,549,911 valid records across three spherical scans. `reduce_e57.py` uses 250,000-record chunks, scan poses and voxel representatives, with a default 500,000-cell cap. The 50 mm reduction contains 159,851 points. NPY data are metres even when an inherited basename includes `_mm`; CSV units are explicit in accompanying metadata. Preserve that distinction.

`select_wing.py` produced 45,508 conservative surface points and 976 key points, including 102 boundary candidates. The ROI excludes the fuselage junction and some aft coverage. It is not a complete aerodynamic edge labeling or guaranteed upper/lower separation. Inspect `output/wing_selection.json` before reusing it.

Manual nTop Import Points: `output/wing_key_points_mm.csv` is original registered world XYZ in mm; `output/wing_global_aligned_mm.csv` is the same selection in the accepted aircraft frame, in mm. Batch evaluation uses the corresponding `_m.csv` variant. Headers are omitted for XYZ import. Keep `requirements.txt`; do not copy the `.deps` numpy version into a new environment without checking scipy compatibility.

## Registration and public planform evidence

The accepted transform in `output/global_registration_validated.json` is a proper rigid transform with scale 1. Fuselage sections supplied a weakly constrained alignment datum, not an independent diameter calibration. A similarity candidate estimated scale 0.997424 but did not improve the comparable native median residual; no scale was adopted. The original user's leading-edge sweep was initially held fixed.

Primary drawing: [BEA F-BTSC final report, Appendix 1](https://bea.aero/fileadmin/documents/docspa/2000/f-sc000725a/pdf/appendix1p.pdf). Local `output/report_sources/bea_appendix1.pdf`, SHA256 `3966e0dd643c699702d79a15ac4643a572dcecf6eaf11992877ad0a411486dc1`. Reuse the retained source if available; if researching additional data, use source geometry and document the projection/calibration.

Both halves were traced and averaged, isotropically normalized to 25.6032 m span, then translated once in X. The raster scale is 67.55 mm/pixel, with visible asymmetry. Reliable comparison band: semispan 1.8-12.5 m. The root and extreme tip are continuations, not measured targets. This calibration cannot independently validate aircraft scale. Published area differences did not justify resizing the model.

## Final block and fitting controls

The final body wrapper is `Concorde BEA Wing Body`; its kernel is `Concorde BEA Native Fields`. Obtain full function signatures from `build_bea_native.py`, `package_bea_wing.py`, or the live registry. Kernel indices: 0 body, 1 upper, 2 lower, 3 LE, 4 TE, 5 camber. The older original aircraft generator has different indices; never interchange them.

Controls: Full Span, Chord Scale, four LE shifts (root/shoulder/outer/tip), two TE shifts (root/tip), X Datum, Midspan Height, Tip Height, Incidence Trim, Midspan Twist Trim, Tip Twist Trim, Thickness Scale, Z Datum. Span defaults to 25.6032 m, scales to 1, trims to 0. Positive X is aft; positive Z up. Dimensional thickness is independent of Chord Scale; slope trims preserve XY rather than rigidly rotating the entire section.

The embedded section approximates the source model's NACA 64A-010 coordinates; it is not an exact Concorde aerodynamic loft. The final native model uses only two custom definitions and no external DAT/CSV/command at runtime. Fixed reference coefficients are in `bea_smooth_basis.json`, `bea_le_compact_basis.json`, and `bea_section_basis.json` under `output/`.

## Select the right entry point

| Task | Entry point and precondition |
|---|---|
| Reduce a new scan | `reduce_e57.py`; inspect CLI options, units, poses and memory cap first. Adapt `select_wing.py` only after reviewing the new ROI. |
| Rebuild final files | `rebuild_bea_package.py`; uses retained coefficients, guards build/signatures, checkpoints current notebook, overwrites derived BEA outputs and reopens workbench. No custom-block editor may be active. |
| Native analysis of the new wing | Open `output/Concorde_BEA_Validation_Workbench.ntop`; inspect controls and CSV paths. Use `bea_evaluate.py` sequentially. Do not run its setup twice in an existing evaluation notebook. |
| Candidate vertical fit | `fit_bea_scan.py`; depends on matching baseline residuals, section/planform coefficients, aligned points and train/holdout mask. Refresh these after a design or selection change. The script is not a general auto-discovery fitting tool. |
| Native geometry checks | `validate_bea_geometry.py`, `verify_bea_body.py`, `verify_bea_solid_edges.py`; inspect their parameter resets and expected baseline before running on user-edited work. |
| Packaging checks | `finalize_bea_block.py`; save/reopen, notebook input/output contract, exact embedded points and runtime dependency audit. |
| Guide | `build_bea_guide.py`, then `check_bea_guide.cjs` for desktop/phone layout and controls. Uses the retained engineering-html template. |

The old `build_bea_wing.py`, inherited-remap prototypes, and expanded-field prototypes are historical experiments. `build_bea_native.py` is the final geometry generator. `prepare_bea_sections.py` is a one-time derivation requiring its source analysis context; routine rebuilds do not need it. Inspect scripts for live mutations before reuse.

## Recorded baseline, not automatic promises for new data

- Native visible-band area: 318.5749 m² vs drawing mean 318.3910 m² (+0.05775%). LE median difference 26.2692 mm, p95 63.8453 mm; TE median 22.4231 mm, p95 179.1187 mm. Do not fit the TE trace's drafting irregularities.
- Actual solid: 108 span stations, 216 edge points; 20 mm inside/outside sign checks passed. Positive enclosed sections and thickness/span/chord control responses passed. Vertical trims did not change LE.
- Baseline scan: 317 reused withheld points, median vertical upper-field residual 33.7149 mm, p95 106.7352 mm. These are not nearest-surface distances or untouched certification data.
- A bounded six-trim trial gave median 34.1743 mm and p95 75.0686 mm. It failed the preselected median-improvement rule, so adopted trims remained zero. `bea_scan_preset.json` distinguishes proposed from adopted controls.
- `bea_package_validation.json` records the 16-input/one-output contract, exact 976-point roundtrip, and no runtime file/command dependencies.

Carry these measurements forward as provenance. Re-evaluate after modifying the model, reference definition, point selection, units, or API version rather than presenting historical checks as new validation.
