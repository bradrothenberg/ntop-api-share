---
name: onshape-bulkhead-modeling
description: Build and revise Onshape aircraft bulkheads with flush plain ribs, protected access openings, continuous collars, rounded junctions, and explicit connector interfaces. Use for bulkhead geometry and its validation, including FeatureScript automation.
metadata:
  release: external
---

# Onshape bulkhead modeling

Preserve functional intent as executable geometry rules. Follow the user's accepted style: simple blade ribs, continuous perimeter caps and access collars, rib tips flush with the caps on both faces, and rounded roots, intersections, and exposed edges. Do not substitute I-beam rib sections unless requested.

## Model from shared datums

- Establish the bulkhead station, local axial direction, outer mold line (OML), skin inner surface, central web thickness, cap depth, rib thickness, grid positions, and protected access volumes explicitly.
- Derive rib projection per face as `(capDepth - webThickness)/2`; use the same cap-depth planes for ribs and access collars. Reject negative projection or insufficient room for the selected rounds. Do not set independent heights that drift apart.
- Intersect the blank with the correct internal structural envelope; the aircraft OML is not the skin inner surface. Fit downstream interfaces to the final blank.
- Form one connected web, perimeter ring, plain rib grid and continuous opening collars. Subtract each full-depth access volume from the entire union. Never leave a rib crossing an intended opening.
- Apply rounds after unions and openings. Enumerate final non-smooth edges; use explicit radii appropriate to thickness. Never silently suppress a failed fillet or claim all edges are rounded from a green feature status alone.
- Seating, drilling and skin fitting can create new sharp edges or disconnect ribs. Recheck the final assembled-state part after these operations. Preserve functional bearing faces and bores; identify any intentionally sharp interface edges.

## Prove the intended result

Require one connected solid per bulkhead, a nonempty modeled part, no material in either protected opening, and no rib projection outside the common cap planes. Use exact volume intersections for each opening independently; intersecting disjoint openings together is a vacuous test. Check that rib tip faces actually reach the cap planes, not only that the total part bounding box fits them.

Audit edge convexity on final B-rep topology and inspect native rendered views. Distinguish tangent face seams from sharp edges. Preserve the previous version and record source, parameters, request timings, model version and raw evaluator results. Test a meaningful dimension change when claiming parametric robustness.

## Connectors and manufacturing intent

A machined clearance or touching pair of solids is not a fastening scheme. For each required load path identify both parent parts, bearing faces, fastener axis, hole/edge distances, grip stack, insertion and tool access, and assembly order. Fit geometry first; drill only the named intended members. Check interference, containment, connectedness, opening clearance and residual ligaments after all connector details. Declare tolerance, fastener and material assumptions; do not infer strength from geometric fit.

Manufacturing release requires specified materials/processes, design loads, joint allowables, fastener specifications, fits/tolerances, inspection and assembly requirements. Continue useful geometry work while requesting missing inputs, but label unreleased geometry accurately. Do not invent certified load capacity or call envelope-only hardware purchased-standard parts.

## Reference implementation

Read [the accepted example](references/accepted-example.md) for the demonstrated geometry, formulas, evidence and limits. The [standalone FeatureScript](references/bulkhead-flush-ribs.fs) is a working starting point, not an aircraft-wide engineering specification. Adapt dimensions and query targeting to the actual model.

Use the user's existing authorized Onshape API or UI connection. Keep API credentials outside skill files, scripts, screenshots and logs. A skill does not itself authorize unrelated document edits or fabrication.
