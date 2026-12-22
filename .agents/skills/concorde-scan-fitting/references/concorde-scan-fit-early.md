<!-- Folded in from the concorde-scan-fit skill, laptop: project-skills/Brad-ian/concorde-scan-fit -->

# Fit aircraft geometry to scanned points

Produce a traceable alignment and a smooth, editable model appropriate to the requested component. Support partial inspection, point export, registration, or fitting without requiring the entire workflow for every request.

For this project's files and replay commands, read [the Concorde project reference](concorde-scan-fit/references/concorde-project.md). Before operating the Notebook API, read [the API and native-geometry reference](concorde-scan-fit/references/ntop-api.md). These contain tested local details; the principles below apply to other aircraft and scans.

## Establish what is measured and what may change

- Identify the source scan, CAD revision, units, scan poses, component, coverage, and any trusted dimensions or datums. Preserve the raw scan and original CAD; work in derived files.
- Separate scanner/world coordinates, the aircraft body frame, and display coordinates. State the axis directions and handedness. Record every transformation in metres, including any optional scale, with its inverse or enough information to reconstruct it.
- Distinguish registration parameters from shape parameters. If the user trusts the leading-edge sweep, initially hold it fixed and investigate pose, coverage, and units before changing the wing.
- A partial scan rarely constrains all of span, chord, thickness, twist, and registration simultaneously. Keep unsupported parameters at a defensible baseline; identify unobserved root, tip, and opposite-surface regions.

## Reduce large scans without losing provenance

Read E57 records in chunks, reconstruct Cartesian coordinates when the source is spherical, reject invalid records, and apply each scan's stored pose exactly once. Decode only needed channels; skip images and color/intensity when unnecessary.

Use spatial reduction rather than every-Nth-point sampling. Retain actual measured representatives per occupied voxel or spatial cell; record the reduction resolution, source counts, poses, bounds, units, and selection criteria. Bound both chunk memory and the number of retained cells. If the cap is exceeded, fail explicitly or use an agreed coarser resolution/ROI/tile strategy; do not silently change precision.

Segment a plausible component and inspect its coverage before fitting. Local density filters can remove isolated returns, but preserve physical edges and thin surfaces. Crop edges, shadows, overlaps between scans, nacelles, and root junctions are not automatically wing boundaries. Label uncertain upper/lower surface membership. Balance samples by spatial coverage so dense scanner regions do not dominate the objective.

For nTop transfer, use a small XYZ CSV with explicit units or a compact embedded point list. Batch CSV import/evaluation is preferable to thousands of individual API calls. Keep a denser reduced reference on disk for review; fitting cost should depend on spatial coverage and model complexity, not raw point count.

## Register the airplane before deforming components

Establish an aircraft frame from reliable shared features: centerline, cross-sections, bilateral structure, longitudinal stations, and visible edges. Use robust rigid registration and inspect residuals across the observed aircraft, not only one easy patch. Require a proper rotation with determinant +1; record intentional mirroring separately.

Test uniform scale only when units or independent physical evidence justify it. Compare rigid and similarity solutions under comparable constraints and on held-out regions. Improvement in training error alone is insufficient. A scan circle fitted with a model-radius prior, or a drawing normalized to CAD span, cannot independently establish absolute scale.

When matching a wing, fuselage, and nacelles together, preserve one shared aircraft registration. Fit component shape within that frame, retaining junctions, symmetry, stations, and attachment constraints appropriate to the design. Avoid independent component transforms that create gaps or hide disagreement. Start with a single component when that is the user's scope.

## Preserve aerodynamic shape while fitting

Fit broad shape controls: span/chord, a few smooth edge offsets, camber height, dihedral/bend, section slope/twist, and thickness. Preserve the intended airfoil family, reasonable thickness, positive chord, edge closure, and smooth spanwise transitions. A geometric approximation to a named airfoil is not an exact or aerodynamically validated loft; describe it accurately.

Prefer robust loss, spatially balanced residuals, small parameter bounds, and regularization toward the baseline and smooth neighboring changes. Estimate noise and coverage before setting tolerances. Reserve whole spatial bands or regions for evaluation; report when those regions have been reused for model selection.

Choose the acceptance rule before comparing candidates. The Concorde work used at least 5% held-out median improvement with no p95 increase; that is a project convention, not a universal threshold. If a candidate fails the agreed rule, restore the baseline and retain the proposed values and results. Do not expand bounds repeatedly just to obtain a lower residual.

When using public planform drawings, measure the outline, verify the projection/aspect ratio, and retain source resolution and asymmetry. Compare equivalent visible bands and chord/edge stations. Distinguish dimensional calibration from span normalization. Do not derive a scale correction from tabulated area when the gross/net/root definitions differ, or fit drafting noise as aircraft curvature.

## Validate the geometry the user will use

- Name the residual: Euclidean point-to-surface distance, normal distance, vertical height, or scalar-field value. Remapped fields are not necessarily signed distances. Two-Z height extrapolation is valid only where linearity and a usable Z derivative have been established; use bracketed root finding when needed.
- Evaluate candidates in the native model. Check the actual solid as well as auxiliary surfaces: boundary points, nearby inside/outside points, positive enclosed sections, root/tip closure, and component junctions. Correct edge fields alone do not prove the solid matches.
- Perturb important controls to check their physical effects and unwanted coupling. Keep XY planform independent of vertical fit controls when that is the chosen parameterization; explain any section-slope approximation instead of calling it a rigid airfoil rotation.
- Save and reopen the result. Verify input/output contracts, units, embedded points or valid CSV paths, build states, and runtime dependencies. Remove external command/file dependencies from reusable geometry when coefficients or profiles can be embedded.

Deliver the requested model/point files plus enough notes to reproduce their transformations and limits. Update project provenance with adopted versus rejected parameters, validation results, scan selection and build versions. Do not claim compatibility with a new API build until its signatures, units, geometry and file roundtrip have been checked.
