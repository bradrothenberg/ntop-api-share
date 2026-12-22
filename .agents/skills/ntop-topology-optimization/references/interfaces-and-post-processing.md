# Interfaces, volume, and post-processing

Read when mounting features, holes, mating geometry, or material around loads/supports must survive.

## Define solid and void requirements

A bore has distinct requirements: its interior stays empty and a finite annulus stays solid. Preserve axial extent as well as radial wall. Define required solid, required void, and designable material separately.

Keep placement parametric. Extend tools beyond target faces according to the modeling skill's overlap guidance. Do not hard-code probe locations that become invalid after dimensional edits.

A selection envelope may extend beyond the design space. The physical required material is its intersection with the original solid after required voids are removed. Measure that physical region, not empty selector space or the bore interior.

Passive cells approximate the envelope at mesh resolution. Use a justified selection margin, inspect selected count, and restore exact geometric solids later. An excessive margin can consume the budget or eliminate design freedom.

## Smooth, restore, then trim

Choose extraction threshold from the density distribution and physical result. A fixed threshold does not preserve the same volume for every optimization.

Use bounded smoothing extents, a grid resolving useful features, and a modest initial iteration count. Inspect before making smoothing or tessellation dramatically finer. Then:

1. Union exact required connection solids into the smoothed topology.
2. Apply intended transitions while retaining required solids.
3. Reapply original permitted bounds and all required voids.
4. Generate the requested surface mesh.
5. Repeat volume, interface, bore, and connectivity checks.

Do not smooth restored collars afterward unless their changed geometry is intentional and reverified. Do not use repeated smoothing or tighter tolerance to conceal poor topology, a disconnected load path, or an incorrect selector.

## Quantify preservation

For each required region R and final solid B, compare volume(R intersect B) with volume(R). Choose the acceptance tolerance in light of integration/meshing accuracy; a displayed ratio of 1 is numerical evidence, not infinite-precision certification.

Keep per-interface values, with an optional combined summary. Probe through the collar thickness and around its circumference using the verified scalar-field sign convention. Probe bore interiors and relevant clearances to confirm voids remain open.

Volume and point checks complement each other. Neither proves minimum wall everywhere, bearing strength, contact behavior, or fatigue life. Those require appropriate geometry/structural checks.

## Connectivity and physical volume

Preserved collars can float separately from an optimized web. Check intended connectivity after smoothing and the actual surface workflow. Multiple components may be intentional in an assembly; do not impose one component universally.

If fragments remain, distinguish extraction artifacts, meshing defects, and lost load paths. Cleanup may be appropriate, but silently keeping the largest component can discard a required connection. Recheck all interfaces, volume, and load paths after cleanup changes the body.

Report density-based and measured physical volume when they differ materially, accounting for restored solids and cleanup. A useful report includes initial/final volume, fraction, per-interface retention, component count, convergence, and completed structural verification.

## Official references

- [Passive regions and preserved geometry](https://docs.ntop.com/help-articles/knowledge-base/optimization/how-to-define-a-passive-region-for-optimization)
- [Smoothen Body](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/modeling/utilities/smoothen-body)
- [Implicit Body from Topology Optimization](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/optimization/post-processing/implicit-body-from-topology-optimization)
- [Defining constraints](https://docs.ntop.com/lessons/intro-to-topology-optimization/defining-constraints)
