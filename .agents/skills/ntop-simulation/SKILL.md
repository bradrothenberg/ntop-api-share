---
name: ntop-simulation
description: Set up, inspect, solve, and verify mesh-based linear-static structural simulations in nTop through the Notebook API, including supports, forces, moments, FE meshing, and refinement. Use for standalone analysis or analysis supporting topology optimization; use ntop-topology-optimization for material-distribution optimization.
metadata:
  release: external
  audience: public
---

# Structural simulation in nTop

Draft scope: linear-static structural analysis. This is not a validated recipe for nonlinear contact, fatigue, dynamics, thermal analysis, or buckling.

Before console work, load [ntop-beta-feedback](../ntop-beta-feedback/SKILL.md), then [ntop-notebook-api](../ntop-notebook-api/SKILL.md). Use [ntop-modeling](../ntop-modeling/SKILL.md) when changing geometry. Those skills own connection setup, block discovery, wiring, units, lists, build-state handling, and local beta feedback; do not duplicate their mechanics here.

Read [FE meshing and verification](references/fe-meshing-and-verification.md) before generating/refining an FE mesh or diagnosing a slow solve. Read [verified API patterns](references/api-patterns.md) for implementation. Its identifiers and quirks were observed on nTop 6.4.0-rc; recheck them on the running build. Read [parameter studies](references/parameter-studies.md) before sweeping geometry parameters through a solve or retaking a study's screenshots.

## Establish the requested outcome

Distinguish the completion level from the conversation and existing notebook:

- **Setup:** connect a reviewable model and identify what remains unbuilt. A setup request does not automatically require a large additional solve.
- **Solve:** complete the specified case and inspect its results and build states.
- **Verify:** perform the checks needed for the requested conclusion. Do not add an expensive model when existing evidence answers the question.

Record geometry units, material properties, supports, load magnitudes/directions/regions, and quantities to evaluate. Reuse the notebook; preserve the source when creating a variant. State consequential assumptions and ask only when missing information prevents a meaningful model. Otherwise progress with reasonable, labeled assumptions within the request.

## Model interfaces and loads deliberately

A hole does not define a support condition. Distinguish a rigidly bolted clamp, rotating pin, bearing support, prescribed displacement, and remote coupling. Fixing all translations around a bore is a clamp-like idealization, not a free pin. Solid elements have translational degrees of freedom; apply a moment through an appropriate transfer mechanism rather than rotational restraints on solid nodes.

- Confirm whether a force is a **total resultant** or a traction. Do not accidentally apply the requested total separately to every node/face.
- Specify moment axis, reference frame, point, and coupling behavior. A rigid remote coupling stiffens the interface; flexible load distribution behaves differently.
- Inspect selected entities against the intended surfaces/nodes. Keep selectors parametric and verify they still find the interface after edits.
- Restrain rigid-body motion without adding artificial supports merely to hide a singularity.
- Keep separate operating cases separate unless their loads act simultaneously.

Reuse named physical load/support definitions for baseline and final-shape comparison when the cases should match.

## Budget meshing and solving

Choose FE order and density from the geometry and response being checked. Separate display tessellation from FE discretization. Inspect surface faces, FE elements, nodes, estimated degrees of freedom, and memory/file impact before launching a substantially larger solve.

Start with a manageable baseline. Refine only when requested accuracy, a failure, or unresolved sensitivity justifies it. Quadratic elements can improve solid bending accuracy, but a dense surface passed directly to a volume mesher can make a modest part impractical. Follow the meshing reference's sizing sequence.

Use bounded API batches, hide intermediates, and leave scalar fields hidden. Do not hold a UI-disabled update pause across unrelated inspection or long waits. Prefer a mode that keeps the app usable where supported.

On timeout, **stop submitting mutations and reconcile the active operation**. Client timeout or SSH disconnection does not cancel native work. Do not retry a mesh/solve or submit another batch simply because no prompt arrived. Confirm any claimed cancellation. If the API cannot cancel busy work, explain that limitation and request manual cancellation only when necessary; do not terminate nTop or discard work as a substitute.

## Verify the conclusion

Require completed states for a result described as solved. Inspect nested failures when a named wrapper only reports dirty; distinguish incomplete work, warnings, failures, and convergence limits.

Choose checks that support the intended conclusion:

- Inspect displacement direction, deformation pattern, plausible scale, and load path; inspect stress where relevant.
- Check force and moment equilibrium from reactions when available. Include force lever arms and use a consistent reference point.
- Compare with an appropriate analytical reference or known result when available; explain differences in boundary conditions and included physics.
- For accuracy claims, compare the same physical response/location across justified mesh changes. Singular edge stress is not a useful global convergence target; displacement convergence does not prove stress convergence.
- For optimized geometry, verify the actual post-processed solid rather than only a density field on the original mesh.

Solver success, retained volume, or plausible displacement is not strength qualification. State the material allowables and contact/geometric assumptions relevant to any claimed margin.

Save editable controls, clear physical assumptions, and meaningful results. Report the case, completed checks, numerical findings, pending work, and material performance/file-size limitations. Follow the feedback skill's end-of-session review.
