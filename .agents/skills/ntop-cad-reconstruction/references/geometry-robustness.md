# Geometry robustness in reconstruction

Gotchas specific to CSG reconstruction, beyond the general boolean/blend judgment in
`ntop-modeling`. Apply the relevant section when the corresponding feature shows up —
this isn't a sequential checklist.

## Grouped profiles

A versioned circle-type block can return a profile rather than a curve on some builds
(and a separate arc-by-angle block a curve instead) — check the exact identifier and
output type live via `list_block_inputs()`/`list_block_properties()` on your own
build rather than assuming which one you have; don't infer it from the block's name
alone.

When relying on a profile's hole/island semantics (an outer loop plus a separate
inner loop, or a disjoint island), confirm the behavior with a small isolated test on
your own build before building it into a larger reconstruction — semantics here have
been observed to be build-specific.

## Fillets and swept-tube mouths

Preserve the throat of a rounded opening separately from its mouth transition when
reconstructing it — limit the expanded mouth geometry to the actual fillet depth
rather than letting it spread further, and probe multiple axial and angular stations
on both sides of the original wall to confirm the transition matches the source rather
than just checking one station.

A handle- or channel-style fillet built from combined planar and out-of-plane distance
fields (rather than a single simple sweep) needs its own tangent-sector gating and its
full analytic canal — a bounded-arc approximation can leave local join errors right at
the transition even when the whole-part volume overlap still looks good. If you're
reconstructing a source surface that's itself a B-spline patch rather than a true
analytic surface, expect (and record) a residual difference between your analytic
approximation and the source patch — that residual is expected, not a bug to chase to
zero.

## Evidence and display warnings

A local construction-circle radius used to build a fillet can change physically after
the geometry it's built on is mapped through a nonlinear coordinate transform (see the
main skill's "Derive fillets from the source surfaces" section) — match offset-surface
contacts in world coordinates after the map, regenerate the center curve with the
post-map radius, and keep any finite endpoint caps clear of a concave fillet region
rather than letting them intrude into it. A fillet pilot verified on one local feature
is not a certification of the same radius elsewhere on the part.

Exact CAD boolean intersection can fail outright on complex-but-valid coincident
solids — that's a solver limitation to record and work around (fall back to a
converged-mesh IoU comparison), not evidence the input geometry itself is invalid.

An imported display mesh needs its own topology check independent of the geometry
comparison — a mesh can be closed, manifold, and correctly oriented and still report
self-intersection. Retaining every source vertex/triangle exactly (no smoothing or
resampling) rules out a resampling-introduced defect as the cause, but doesn't by
itself prove the self-intersection is a false positive — treat an unexplained warning
as open, not resolved, until you've actually isolated its cause.

Never make a warning go away by swapping in a different metric or silently accepting a
different mesh than the one that was actually checked. Test any transport or repair
change in a separate copy, keep the previously-accepted geometry and its evidence
intact while you do, and report each kind of check (render, exact-graph audit, source
comparison, timing) as establishing only what it actually establishes — a passing
render doesn't confirm geometry accuracy, and a passing geometry accuracy check
doesn't confirm the render or export succeeded.
