---
name: ntop-topology-optimization
description: Set up and run density-based structural topology optimization in nTop, preserve connection material, inspect convergence, smooth and extract the physical result, and verify its volume and connectivity. Use ntop-simulation for the underlying structural model and final FE verification.
metadata:
  release: external
  audience: public
---

# Topology optimization in nTop

Draft scope: density-based structural topology optimization with an FE design space. This is not a general recipe for field/parameter optimization or manufacturing qualification.

Before console work, load [ntop-beta-feedback](../ntop-beta-feedback/SKILL.md), then [ntop-notebook-api](../ntop-notebook-api/SKILL.md). Use [ntop-simulation](../ntop-simulation/SKILL.md) for physical cases and FE verification, and [ntop-modeling](../ntop-modeling/SKILL.md) for geometry and post-processing.

Read [interfaces and post-processing](references/interfaces-and-post-processing.md) when preserved geometry matters. Read [verified API patterns](references/api-patterns.md) for block lookup, passive FE regions, convergence history, and extraction. Leave transport, wiring/lists, and enum-import mechanics in the existing API skill.

## Define the optimization problem

Distinguish preparing a setup from delivering a completed optimized shape. Reuse the notebook and honor the user's geometry, cases, and meshing preferences. State consequential assumptions; do not turn one example's dimensions, torque, volume target, or tolerances into global defaults.

Establish:

- A design space, material, and credible support/load model. Use a baseline solve or existing evidence sufficient to establish a plausible load path; do not automatically add a large verification study.
- An objective and constraints preventing the trivial all-solid/all-void solution. Compliance minimization with a volume budget is a stiffness problem, not a strength guarantee.
- Whether loads act together or represent separate cases. Preserve separate cases and choose weighting deliberately where needed.
- Required solids and voids: connection collars, bores, mating faces, clearances, and finite material envelopes around interfaces.
- A manageable mesh and filter scale, using the simulation skill's size/budget preflight before major refinement.

## Protect geometry explicitly

Define required connection material as named, parametric solid regions with finite thickness. Preserving only a loaded/restrained surface does not establish a useful collar wall or connected final part.

Use a suitable **volumetric FE region** for Passive Region Constraint. Verify it selects nonempty cells in the correct design-space mesh and that the consumer builds. A generic region accepted at wire time may still be unsuitable at build time.

Compare protected volume with the volume budget and leave material to connect the interfaces. A feasible fraction alone does not prove a useful load path. Keep intentional holes as voids in both the design space and final trimming rather than trusting density thresholding to preserve them.

## Run and inspect convergence

Configure objective, complete cases, constraints, passive regions, filter, and convergence settings before connecting the expensive solve. Choose saved-iteration storage deliberately; retaining every increment can inflate artifacts.

Inspect completed/warning state and convergence history. Distinguish objective convergence, density change, satisfied constraints, and an iteration cap. `e_OK` alone is not a quantitative convergence report. On timeout, follow simulation/API reconciliation rules rather than rerunning blindly.

Refine when the topology or required accuracy warrants it. A finer mesh with the same filter need not produce finer physical features. Changing the filter changes the optimization problem; report that separately.

## Produce the physical solid

For a smooth part with preserved interfaces, use this preferred sequence:

**Extract density surface → smooth topology → restore exact required solids → trim original bounds and voids → generate the chosen surface mesh → inspect topology and volume.**

Follow explicit project preferences. The originating workspace requires smoothing before meshing and AT with sharpening, and prohibits MFIB 2. These are project rules; example tolerances are not universal defaults.

Use bounded smoothing extents and grid/iteration settings suited to retained features. Smoothing may remove struts, close holes, shrink collars, and change volume. Restore exact connection solids afterward and trim bores/bounds last. Repeat checks after any later blending or post-processing.

Measure separately:

- Density-weighted optimization volume fraction and constraint satisfaction.
- Actual final solid volume/fraction relative to the original design space.
- Retained material within **each** required connection region.
- Intended component count, closure/manifoldness, open bores, and load-path continuity.

Do not call a 50% density constraint a 50% physical part without measurement. Restoration may increase physical volume. If the user specified a physical-volume target, adjust extraction or optimization deliberately and repeat preservation/connectivity checks. Do not silently weaken collars to hit the number.

## Verify and deliver at the requested level

For claims about final structural performance, pass the actual finished solid and the same physical cases to `ntop-simulation`. Use an appropriate FE boundary/volume mesh rather than blindly feeding a dense display mesh into a large quadratic solve. Describe pending verification honestly.

Save editable controls, preserved regions, convergence evidence, finished geometry, and volume/connection diagnostics. Leave the requested result visible, with scalar fields hidden. Report physical volume, interface preservation, convergence, and what verification actually completed. Review/log API findings through the existing feedback skill.
