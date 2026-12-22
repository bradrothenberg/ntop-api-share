---
name: ntop-modeling-logic
description: How to do implicit (field-based) modeling in nTop when your instincts come from B-rep CAD. Covers thinking in fields instead of faces and edges, the implicit equivalent of common CAD moves (fillet, chamfer, through-hole, up-to-face, shell, pattern), boolean order, blend timing, overbuild-then-trim, overlap tolerances, distance vs. non-distance fields, building bodies from field math, drafting cast or molded parts, checking geometry by sampling the field, and field-based manufacturability checks (draft, undercut rays, mold halves). Use whenever you plan or build geometry in nTop, through any interface, and especially when the CAD way to do something doesn't exist or behaves differently.
metadata:
  release: external
  audience: public
---

# Implicit modeling logic

Most modeling instincts come from B-rep CAD: sketch, extrude to a face, pick an edge,
fillet it, read the result off the feature tree. nTop is implicit. Many of those moves
don't exist, and the ones that look similar often behave differently. This skill is
about how to think and plan in implicit terms. It isn't about any one interface. The
block names used here (Boolean Union, Offset Body, Evaluate Field...) are nTop's
vocabulary, whether the blocks are wired in the GUI, called through an API, or
described in a plan.

## The core shift: a body is a field

An implicit body is a scalar field over all of space: negative inside, zero on the
surface, positive outside. In the ideal case (a *signed distance field*, SDF) its value
is the distance to the nearest surface.

What follows from that:

- **There are no faces, edges or vertices to select.** You can't pick "the top face" or
  "this edge". You describe *where in space* something should happen, with another body,
  a plane, or a field.
- **Every operation is math on fields.** A union is a min of fields, an intersect is a
  max, a subtract is a max with a negated tool. An offset subtracts a constant from the
  field, and a blend is a smoothed min or max.
- **The model is a composed function, evaluated on demand.** Nothing is baked into
  topology. Every input stays inside the composition, including bodies that were
  "removed" (see "Modeling principles").
- **Infinite geometry is normal.** Half-spaces, slabs, infinite cylinders and 2D profiles
  are ordinary bodies. They are often the best tools, because they have no end faces to
  collide with anything.
- **Field quality matters, not just the surface.** Two bodies with the same zero surface
  can have different fields around it. Offsets, shells, blends and meshing all read the
  field, so a "correct-looking" body can still give wrong downstream results.

## CAD habit → implicit equivalent

| CAD habit | Do this instead | Why |
|---|---|---|
| Union sharp, then fillet the edge | Set the blend radius on the boolean itself | There's no edge to fillet afterwards; the boolean is where the transition lives. |
| Chamfer an edge afterwards | Set the Chamfered blend type on the boolean that forms the edge | Same reason as fillets: the edge only exists where two bodies meet. Fall back to trimming geometry only when the blend can't do it (see "Modeling gotchas"). |
| Through-hole exactly as tall as the part | Make the tool longer than the part at both ends, or infinite (a 2D profile or infinite cylinder) | Flush end faces leave hidden zero surfaces that resurface under offsets. |
| Extrude "up to face", or size a feature to end exactly at another face | Overbuild past where it should end, then trim with a half-space or slab as the last step | Trimming last gives one clean defining surface instead of two coincident ones. |
| Shell with a face removed | Shell the whole body, then subtract a tool through the opening | There's no face to remove; the opening is just another boolean. |
| Size each part exactly so mating faces touch | Stagger or overlap them, or derive one from the other (`solid = blank − fluid`) | Coincident zero surfaces between bodies break meshers and solvers downstream. |
| Scale a part non-uniformly | Expect a non-distance field; check the gradient before you offset or shell it | Stretching scales the gradient, so offsets come out scaled too. |
| Draft the faces of a cast or molded part | Offset the untrimmed body by a field that grows with distance from the neutral plane, `tan(angle) × (z_neutral − \|z\|)`, then trim | There are no faces to tilt. A position-dependent offset tilts every side face at once. It slightly changes the gradient length (by about 1/cos of the draft angle), so check it before any later shell. |
| Measure the result: bounding box, volume, mass | Also probe the field at the points the design predicts | Volume and bounding box can match while the shape is wrong. |
| Delete a feature to get rid of it | Rebuild without it | A body booleaned away is still inside the composition. |

## Modeling principles

- **A boolean'd-away body never really leaves the model.** A body removed by a subtract
  or intersect still exists inside the composed function. It can resurface under a
  later offset that reaches back into the region it used to occupy. If geometry looks
  wrong only after adding an offset downstream of a boolean, suspect a "removed" body
  reappearing before you suspect the offset math.
- **Blend timing: smooth the boolean, don't fillet afterwards.** A rounded or chamfered
  blend on the union or subtract itself is the smooth transition. Unioning sharp and
  rounding over the seam afterwards works on the wrong representation and won't compose
  the same way under an offset. Choose the blend at the boolean.
- **Identical zero surfaces can hide different field shapes.** A sharp max and a
  smoothed max can look the same at the surface but diverge once anything downstream
  offsets them. Sharp corners stay sharp through an offset; blended ones round further.
  If an offset result looks unexpectedly rounded or sharp, check which boolean variant
  built the body it's offsetting.
- **Overbuild, then trim last.** Make intersect and trim operations the final step.
  Build tool bodies oversized and cut them down at the end rather than sizing them
  tight up front. See [boolean bulge handling](examples/boolean_bulge_handling.md).
- **Not every valid implicit is a distance field.** Stretching a body by remapping its
  coordinates keeps the right surface but scales the field's gradient. Offsets and
  shells measure "distance" in field units, so they come out distorted wherever the
  gradient length isn't 1. Before you offset or shell a remapped, scaled or hand-written
  field, check the gradient length (see "Verifying geometry"). See
  [non-SDF example](examples/non_sdf_example.md).
- **Fix field quality in the field, not by meshing.** Meshing a body and importing the
  mesh back as an implicit does give a clean distance field, but it is slow, loses
  sharp detail at the mesh size, and cuts the model's link to its parameters. Look for a
  field-only construction first: a remap that shifts or scales a field back to unit
  gradient, a different partner field in a blend, or a boolean order that never makes
  the bad field. Use the mesh round trip only when no field construction exists, and
  say so.
- **Keep it parametric.** Drive positions and sizes from a few named design parameters
  rather than hard-coding coordinates you computed by hand. In an implicit model, a
  change to a parameter recomputes everything downstream for free.

## Modeling gotchas

- **Blend radius 0 isn't Sharp.** A boolean's Blend type defaults to Rounded. At radius
  0 its surface is right, but its field isn't a distance (seen on 6.5.3):
  - **Union:** where both bodies overlap it reads `−sqrt(a² + b²)`, not `min(a, b)`
    (−4.24 where a sharp union reads −3).
  - **Intersect:** beside faces that coincide it reads about √2 × the distance outside
    (1.414 where a sharp one reads 1.0).

  Anything that later reads field values inherits the error: an offset or shell (a
  thinner wall), a downstream blend, a probe of a thickness, and the field-based checks
  under "Analysis on the field". When you want an exact `min` or `max`, set Blend type
  to Sharp. Large blends also grow convex outlines away from the seam (a 14 mm blend grew
  an r16 boss by 3–4 mm on 6.4.2), so keep blends small where the outline matters, and
  probe it.
- **Overlap boolean tools; don't butt them flush.** A tool whose face coincides with
  the target's face gives two zero surfaces at the same location, which shows up as
  surface noise at the cut and as unexpected results under later offsets. When a tool
  matches the target along some axis (a through-hole as tall as its block, a boss as
  tall as its pocket), extend it past the target's faces at both ends. **The overlap
  must be at least as large as any offset you plan to apply downstream.** When the tool
  can't hit anything it shouldn't, an infinite tool is best: subtract a 2D profile or a
  half-space, which has no end faces at all. See
  [boolean subtract invisible zeros](examples/boolean_subtract_invisible_zeros.md).
- **Don't taper a feature to zero against another surface.** A rib or boss that thins
  to nothing where it meets a wall leaves a grazing end that a smooth union turns into a
  bump on the wall. Give the feature full section to the end and trim it with a plane, or
  stop it short with a rounded end.
- **The overlap rule also applies between separate bodies.** When two bodies are used
  together downstream (fluid and solid domains in a CHT model, parts of a multi-body
  export, a body and the region used to select its boundary), any face they share in
  the same plane is a coincident zero surface. Deriving one body from the other
  (`solid = blank − fluid`) keeps the interior interface consistent, but it does
  **not** fix faces where both bodies *end* in the same plane, such as a coolant port
  and its boss starting at the same Z. Stagger the ends so one body clearly protrudes
  past the other. For voxel-based consumers (nTop Fluids / LBM), stagger by at least 2
  cells. For an inlet or outlet, let the fluid stick out past the solid and make the
  boundary-selection body cover the protruding end.
- **Fluids CHT symptom:** "Fluid domain N is not watertight" usually means a coincident
  face between domains, not a leak in the fluid. Check shared end faces (ports, flanges,
  caps) first.
- **Chamfer with the Chamfered blend type.** Set Blend type to Chamfered on the boolean
  that forms the edge and size it with Blend radius. It's the same "blend at the
  boolean" rule as for fillets. Only when the blend can't produce the chamfer, fall back
  to trimming geometry: a half-space per flat edge or a cone for a circular edge, placed
  through the two points the true chamfer touches and subtracted with a sharp blend.
  The blend can't do it when the edge isn't formed by a boolean you control, or when
  the chamfer needs a different angle or unequal setbacks (the Chamfered blend's angle
  can't be changed). Either way, confirm the size by probing the predicted chamfer face,
  not by volume. Removed volume can scale roughly linearly with blend radius, so a
  radius calibrated against volume alone can still be the wrong size.
- **Check a default before working around it.** Extrude Profile's Symmetric input
  defaults to off, so it extrudes the full distance in one direction from the profile
  plane, and its Direction defaults to the profile's normal. Read the block's docs
  rather than assuming CAD conventions.
- **A field-derived body has infinite bounds.** Give it a finite bounding box (Set
  Bounding Box) before anything that needs a domain: meshing, display, volume.
- **For evaluation meshes (clearance checks, volumes, previews), use a coarse mesh.**
  A fine surface mesh can take minutes and isn't needed to answer "does this clear?".

## Verifying geometry

That a model builds without errors says it evaluates, not that the shape is right. The
field itself is the most direct check: Evaluate Field reads its value at a point, and
Evaluate Field Gradient reads its slope. Confirm the sign convention once against a
known-solid and a known-void point rather than assuming it.

- **Feature placement:** sample at the exact coordinates the intended geometry predicts:
  a point just inside and just outside each face you placed, the hole axis, a blend's
  predicted surface. Expect values near 0 on the surface and the right sign on each side.
- **Distance-field check before an offset or shell:** the gradient length near the
  surface should be about 1. Values well off 1 (the stretched sphere gives 0.5 along its
  stretched axis) mean the offset or shell will be scaled by that factor there.
- **Coincident faces between bodies used together:** at every place two bodies meet or
  end together (port mouths, end caps, mating faces), probe *both* bodies at the face
  center. If both read about 0 (|f| below roughly a tenth of the smallest downstream
  resolution: cell size, mesh size, offset), the surfaces coincide. Stagger one before
  you build anything that consumes both.
- **Blend-based features need a direct geometric check, not just volume or bounding
  box.** A build can match its target volume closely while a chamfer is visibly the
  wrong size. Only probing at the predicted surface location catches this.
- **Bounding boxes can lie once a polar-array body is in a union.** If a reported box
  is impossible (larger than every individual body's own box), probe the predicted
  true face instead.
- **Watch for zeros that don't cross.** A field can be exactly 0 on a whole sheet
  without changing sign across it. The simplest case is `min(a, −a) = −|a|`: zero
  where `a` is, negative on both sides. Any min/max composition that uses a field and
  its own negation (classification fields like `min(a, max(−a, b, …))`) can do the
  same, and so can two bodies whose faces touch exactly. On a sample grid these sheets
  look like surfaces that aren't there. When you classify points by sign or find
  surfaces by sign changes:
  - keep sample points off round coordinates, where the sheets tend to sit;
  - decide what an exact 0 counts as (for example "not inside") and apply it everywhere;
  - count a sign change as a surface only when the values on either side differ by a
    real amount, say a third of the sample spacing for a distance-like field.
- **Probe as you build.** Check each feature right after adding it. A mistake found
  then is cheap; found after five more booleans, it isn't.

## Analysis on the field

Many manufacturability checks don't need a mesh. The field already answers "how far is
the nearest material?" and "is there material in that direction?":

- **Pull-direction rays (undercuts):** from each surface point, step along the pull
  direction by the field value there. That value is the radius of a sphere known to be
  empty, so the step can't jump through material. A ray that leaves the part's box has
  escaped; one that reads a negative value has hit material, and the face is an undercut.
  The face's draft angle comes from Evaluate Field Gradient.
- **Material above or below:** the union (min) of copies of the part shifted down the
  pull axis in small steps is negative wherever material lies somewhere above a point.
  That one field splits a two-part mold into the half that lifts and the half that drops.

The rays need a distance-like field (gradient length about 1 or less), or a step can
overshoot into material; scale the steps down where the gradient is steeper. Build the
part and the shifted-copy unions with Sharp booleans (see "Blend radius 0 isn't
Sharp"). See
[field-based analysis](examples/field_based_analysis.md) for a worked case with
expected probe values.

## Field modeling

Some geometry is easiest to write directly as field math, such as a GLSL or paper
signed-distance function. See [field modeling](references/field-modeling.md) for the
position field, the GLSL-to-block mapping, turning a field into a body, extruding a 2D
field, and checking the port against the source formula. The worked port is
[SDF chain link](examples/sdf_chain_link.md).

## Parametrizing curves

For "make these curves parametric" on a profile given as fixed points, see
[parametrizing curves](references/parametrizing-curves.md). It covers reading the
shape family (tangent joins vs. creases), choosing design-intent parameters, and
checking that the defaults reproduce the original.

## Worked examples

[examples/](examples/README.md) has five examples. Four are ported from notebooks that
were built and verified in nTop: union bulges, subtract tools with coincident faces, a
non-distance field, and a GLSL SDF port. Each shows bad, better and best versions side
by side, with the reasons and the expected probe values. The fifth, field-based
analysis, has values worked out from the math and hasn't been built in a notebook yet.
