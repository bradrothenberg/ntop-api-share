---
name: ntop-modeling
description: Sequence and verify geometry built through the nTop Notebook API — build-loop workflow, boolean order, blend timing, overlap tolerances, geometry verification, and building bodies from field math (porting GLSL/SDF formulas to scalar and vector field blocks). Assumes the console mechanics in `ntop-notebook-api` (block ids, variables, wiring, units, lists, build-state verification); load that skill first for the API surface itself, this one for the modeling judgment layered on top.
metadata:
  release: external
  audience: public
---

# Building geometry through the nTop Notebook API

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

This skill is judgment: what order to build things in, how to sequence booleans and
blends, when to reach for list processing, and how to check the geometry is actually
right. The API surface underneath it — getting a console, block ids, variables, wiring,
units, lists, verifying build state, recipe import — is `ntop-notebook-api`; load it
first, every call below assumes it. Recheck build-specific limitations when the API
changes.

**Load-bearing rules from `ntop-notebook-api`, worth repeating here because a build
sequencing mistake is expensive to unwind:**

- **The moment a computed block's output feeds more than one input, wrap it in
  `add_variable()` and reference the variable id downstream — never the raw block id.**
  Reusing a plain block's id for 2+ connections silently drops all but one, with no
  error anywhere the console can see, and the failure surfaces much later, on an
  unrelated node.
- **Prefer editing the existing graph through the live API.** For simplification,
  rewire retained geometry and delete unwanted blocks directly. Use recipe JSON
  primarily for inspection, with individual block workarounds and very large
  builds as the exceptions described in `ntop-notebook-api`'s
  [preferred editing workflow](../ntop-notebook-api/SKILL.md#preferred-editing-workflow).
- **Name anything you'll need to delete or reorder later.** A block wired away without a
  name still resolves for reading and setting values, but `delete_block()` and
  `move_block()` still refuse a nested id.
- **Destructive calls take no confirmation.** `new_notebook()`, `open_notebook()`,
  `save_notebook_as()`, `export_as_recipe()`, `import_recipe()` and `delete_section()`
  can discard or overwrite work silently. Flag one before running it.

## The build loop

Five steps, in this order. Every step exists to keep console round trips down — see
`ntop-notebook-api`'s "Talking to the console" for why.

1. **Look up identifiers before you write any code**, per `ntop-notebook-api`'s "Finding
   blocks" — a local registry, nTop's docs search for what a block is *for*, or
   `list_available_blocks()` as a last resort. Don't burn a console round trip finding
   out a string was wrong.
2. **Keep a reusable build in one source function or module**, rather than an
   unrecorded chain of ad hoc console sends. A saved plan may still split *execution*
   into bounded batches without splitting its source of truth.
3. **Validate before you send**, if you have any way to do so offline — checking block
   identifiers, parameter names and property names against a registry catches the
   common mistakes (a typo'd identifier, a whitespace-in-generic-type slip, the fan-out
   mistake above) before they cost a round trip.
4. **Execute at a scale the instance can handle.** Design for the fewest blocks first,
   especially at top level: lists and custom blocks rather than flat copies. Be wary in
   the hundreds, and almost never build a flat notebook of 250–500+ blocks (see
   `ntop-notebook-api`'s "Keep the block count low"). A small build is one round trip. For
   expensive graphs, sweeps, or many displayed implicits: batch operations, hide
   intermediates as you add them (before they build), and wrap bulk edits in `with notebook.paused_updates():` (see
   `ntop-notebook-api`'s [verification and recipe import](../ntop-notebook-api/references/verification-and-recipe-import.md)
   for measured speedups). A client-side timeout does not cancel native work in nTop —
   reconcile status before retrying. For anything that may run past a minute (sweeps,
   fine meshes, bounding-box refinement), follow `ntop-notebook-api`'s "Long-running
   calls": time one case, log progress, watch, and act on a stall.
5. **Verify numerically.** Read `block_state()` (or your own wrapper around it) plus the
   value of the relevant named variables. `e_DIRTY` means **unbuilt**, not error;
   `e_FAILED` means **error**. Neither missing errors nor existing numeric outputs alone
   establish a completed, correct result. Add the geometry checks under "Verifying
   geometry" below when the requested feature needs more than a build-state check.

## Worked examples

[examples/](examples/README.md) holds notebooks built and numerically verified through
this workflow, each with its recipe JSON. Read an example's recipe before explaining or
imitating it.

## Field modeling

For geometry defined as field math rather than primitives — porting a GLSL/paper
signed-distance function, or any custom `real_field` that should become a body — see
[field modeling](references/field-modeling.md): the GLSL-to-block mapping, constants in
field inputs, the `body` property that turns a field into an implicit, and checking
the port against the source formula.

## Parametrizing an existing sketch

For "make these curves parametric" on curves already in the notebook, see
[parametrizing sketches](references/parametrizing-sketches.md). It covers reading the
original control points, telling deliberate creases from tangent joins (ask the user
when it's ambiguous), choosing design-intent parameters that keep the shape family,
driving the existing point blocks so downstream ids survive, and checking that the
defaults reproduce the original.

## Modeling principles

Conceptual background on implicit modeling that changes how you sequence a
build:

- **A boolean'd-away body never really leaves the graph.** Implicit geometry
  is a composed function evaluated on demand, not a baked mesh — a body
  removed by a boolean subtract/intersect still exists inside the
  composition. It can resurface under a later offset that reaches back into
  the region it used to occupy. If geometry looks wrong only after adding an
  offset downstream of a boolean, suspect a "removed" body reappearing before
  suspecting the offset math itself.
- **Blend timing: smooth the boolean, don't fillet after.** A rounded or
  chamfered blend on the union/subtract itself is the smooth transition;
  unioning sharp and rounding over the seam afterward is post-processing on
  the wrong representation and won't compose the same way under an offset.
  Pick the blend at the boolean, not later.
- **Identical zero surfaces can hide different field shapes.** A sharp max
  and a smoothed max can look the same at the surface but diverge as soon as
  anything downstream offsets them — sharp corners stay sharp through an
  offset, blended ones round further. If an offset result looks unexpectedly
  rounded or sharp, check which boolean variant built the body it's
  offsetting, not just the offset's own parameters.
- **Overbuild, then trim last.** Sequence a build so intersect/trim
  operations are the final step, not an early one — build tool bodies
  oversized and cut them down at the end rather than sizing them tight up
  front. This is also why boolean penetration matters (below): oversizing now
  is what makes a clean trim possible later.
- **Draft a cast or molded part with a position-dependent offset.** There are
  no faces to tilt. Offset the untrimmed body by a field that grows with
  distance from the neutral plane, `tan(angle) × (z_neutral − |z|)`, built
  from math blocks off the draft-angle variable, then trim. One offset tilts
  every side face at once. It changes the gradient length by about 1/cos of
  the draft angle, so check the gradient (see the non-SDF example) before any
  later shell.
- **Fix field quality in the field, not by meshing.** Meshing a body and
  importing the mesh back as an implicit does give a clean distance field,
  but it's slow, loses sharp detail at the mesh size, and cuts the notebook's
  link to its parameters. Look for a field-only construction first: a remap
  that shifts or scales a field back to unit gradient, a different partner
  field in a blend, or a boolean order that never makes the bad field. Use
  the mesh round trip only when no field construction exists, and say so.

## Modeling gotchas

- **Blend radius 0 isn't Sharp.** A boolean's Blend Type defaults to Rounded
  (enum 0). At radius 0 its surface is right, but its field isn't a distance (6.5.3):
  - **Union:** where both bodies overlap it reads `-sqrt(a² + b²)`, not `min(a, b)`
    (−4.24 where a sharp union reads −3).
  - **Intersect:** beside faces that coincide it reads about √2 × the distance
    outside (1.414 where a sharp one reads 1.0).

  Anything that later reads field values inherits the error: an offset or shell (a
  thinner wall), a downstream blend, a probe of a thickness. For exact `min`/`max`,
  set Blend Type to Sharp (enum 2) through one recipe-seeded `core.var<blend_enum>`
  shared by every sharp boolean (see `ntop-notebook-api`'s recipe enum fallback).
  Large blends also grow convex outlines away from the seam: a 14 mm blend grew an
  r16 boss by 3–4 mm (6.4.2). Keep blends small where the outline matters, and probe
  it.
- **`two_point_line`'s `direction` and `start tangent` point from Point 2 to Point 1**
  (6.3.3 to 6.5.3). Only `end tangent` points from Point 1 to Point 2. For the
  start-to-end direction, use `end tangent`, or subtract `start point` from `end point`.
- **A `plane_from_normal` body is the half-space behind its normal.** Its field is the
  signed distance along the normal: +1 at 1 mm in front, −1 at 1 mm behind (6.5.3).
  So subtracting it keeps the side the normal points to, and intersecting with it
  keeps the side behind. Point the normal accordingly, or use the `inverted` property.

More single-block behaviours (lofts and sweeps, divisor fields, profile closure,
bounding boxes, `map_from_lists`, `volume_integral`, `closest_point_on_implicit`,
`warp_cell_map`) are in [block behaviours](references/block-behaviours.md).

- **Overlap boolean tools, don't butt them flush.** A tool whose face is
  coincident with the target's face gives the implicit evaluator two
  zero-surfaces at the same location — false surface noise right at the cut.
  Any time a tool is sized to exactly match the target along some axis (a
  through-hole as tall as its block, a boss as tall as its pocket), extend it
  past the target's face at both ends. **The overlap needs to be at least as
  large as any offset you plan to apply downstream of that boolean** — a
  bare-minimum overlap that's fine for the boolean itself can still be too
  shallow once an offset reaches back through it.
- **Don't taper a feature to zero against another surface.** A rib or boss
  that thins to nothing where it meets a wall leaves a grazing end that a
  smooth union turns into a bump on the wall. Give the feature its full
  section to the end and trim it with a plane, or stop it short with a
  rounded end.
- **The overlap rule also applies between separate bodies, not just inside a
  boolean.** When two bodies are consumed together downstream (fluid and
  solid domains in a CHT model, parts of a multi-body export, a body and the
  region used to select its boundary), any face they share in the same plane
  is a coincident zero surface. The downstream consumer sees two zero level
  sets in the same place, and the failure usually names something else.
  Deriving one body from the other (`solid = blank - fluid`) keeps the
  interior interface consistent, but it does **not** fix faces where both
  bodies *end* in the same plane. The classic case is a coolant port and its
  boss both starting at the same Z: the port mouth becomes a shared exterior
  edge. A flush inlet face looks like the clean CAD answer, and that is the
  trap. Fix: stagger the ends so one body clearly protrudes past the other.
  For voxel-based consumers (nTop Fluids / LBM), stagger by at least 2 cells,
  since voxelization inflated bodies by about 1–1.5 cells on build 43139. For
  an inlet or outlet, let the fluid stick out past the solid and make the
  boundary-selection body cover the protruding end.
- **Fluids CHT symptom map:** `Meshing failed: Fluid domain N is not
  watertight` (N was 0-based over the Virtual Model's Domains list on build
  43139) usually means a coincident face between domains, not a leak in the
  fluid. Check shared end faces (ports, flanges, caps) before anything else,
  using the coincident-face check under "Verifying geometry" below.
- **Keep geometric calculations in nTop.** Build points and dimensions from
  math blocks off a notebook variable rather than computing coordinates
  outside nTop and passing raw values — the point of scripting a build is a
  notebook that stays parametric after the script exits.
- **Check a bool's default before working around it.** An extrude block's
  "symmetric" flag commonly defaults unchecked — extruding the full distance
  in one direction from the profile plane, not split around it — which is
  exactly what a from-below-to-above hole extrusion wants, and its direction
  input (if separately settable) commonly defaults to the profile's own
  normal when left unset. Confirm a default from the checkbox state or the
  docs rather than assuming it.
- A polar-array-body block arrays an implicit body around an axis, typically
  taking a body, an angular spacing, a count (as an integer — see the
  round-property path in `ntop-notebook-api`'s [blocks and wiring](../ntop-notebook-api/references/blocks-and-wiring.md) for
  driving it from a computed real), and an axis.
- **Chamfer with the Chamfered blend type.** Set Blend type to Chamfered on
  the boolean that forms the edge and size it with Blend radius. It's the same
  "blend at the boolean" rule as for fillets. Only when the blend can't
  produce the chamfer, fall back to exact sharp geometry: an infinite
  half-space per flat edge, or a cone for a circular edge, positioned to pass
  through the two points the true chamfer touches and subtracted with a
  sharp blend. The blend can't do it when the edge isn't formed by a boolean
  you control, or when the chamfer needs a different angle or unequal
  setbacks (the Chamfered blend's angle can't be changed). Either way, confirm
  the size by probing the predicted chamfer face (see "Verifying geometry"),
  not by volume. Removed volume can scale roughly *linearly* with blend
  radius, so a radius "calibrated" against volume alone can still be the
  wrong size. For the fallback, a boolean's list-typed Bodies-style input typically accepts a single scalar
  `implicit`-typed *property* (a plane's or cone's body property) via a
  direct `connect_block_property()`, no list-append needed, the same way a
  lone block's own output does — `append_to_list()` itself generally can't
  take a property, only a block's own output.

- **For evaluation meshes (clearance checks, volumes, previews), use
  adaptive tets at a coarse size, never a fine `implicit_to_mesh`.** The
  fine mesh can take minutes and isn't needed to answer "does this clear?".
- **Probe through `batch_probe.py`**, not a hand-built evaluation list: one hand-built
  ray-cast or field-evaluation list with ~200 points hung the console, while the script
  does 1000 points in ~0.25 s (`ntop-notebook-api` batch probing). Probe one feature at
  a time to localise failures.
- **Before a long build, scan for empty inputs.** Export a recipe and look
  for `null` inputs on the blocks you just added. An unwired required input
  stays `e_DIRTY` silently, and waiting on it wastes the whole build time.

## Verifying geometry

Build-state checks (`block_state`, `get_block_input_meta`) confirm a graph is wired and
built — they don't confirm the *shape* is right. Add these when the feature itself is
what's in question:

- **Check for coincident faces between bodies that will be consumed
  together.** At every place two bodies meet or end together (port mouths,
  end caps, mating faces), evaluate *both* bodies' scalar fields at the face
  center with an "evaluate field at point" block. If both read about 0 (|f|
  below roughly a tenth of the smallest downstream resolution: cell size,
  mesh size, offset), the surfaces coincide. Stagger one body (see "Modeling
  gotchas") before building anything that consumes both. This takes seconds;
  finding the same problem from a downstream mesher error can take hours.
- **A blend-based feature (a chamfer/fillet via a blend enum) needs a direct
  geometric check, not just volume/bbox.** A "evaluate field at point"-style
  block reads a body's own scalar field at a chosen point — negative usually
  means solid, positive means void (confirm the sign against a known-solid
  and known-void point first, don't assume it). Spot-check the exact
  coordinates the target geometry predicts before trusting the feature. A
  volume-integral match is necessary but not sufficient — a build can match
  its target volume closely while a chamfer is visibly the wrong size, with
  the volume agreement purely coincidental. Only reading the field at the
  predicted surface location catches this.
- **A "bounding box" property can be unreliable specifically once a
  polar-array body is part of a union** — not a real geometry defect, just a
  bad reading, in at least one observed build. If a reported bbox is
  impossible (past every individual body's own bbox, which a correct union
  bbox can't be), sample the field at the predicted true face location
  instead of trusting the bbox reading, especially when a polar/patterned
  array is in the union.
- **Watch for zeros that don't cross.** A field can be exactly 0 on a whole
  sheet without changing sign across it. The simplest case is
  `min(a, −a) = −|a|`: zero where `a` is, negative on both sides. Any min/max
  composition that uses a field and its own negation (classification fields
  like `min(a, max(−a, b, …))`) can do the same, and so can two bodies whose
  faces touch exactly. On a probe grid these sheets look like surfaces that
  aren't there. When you classify `batch_probe.py` results by sign or find
  surfaces by sign changes:
  - keep the probe points off round coordinates, where the sheets tend to
    sit (the same reason `closest_point_on_implicit` queries stay off
    symmetry planes);
  - decide what an exact 0 counts as (for example "not inside") and apply it
    everywhere;
  - count a sign change as a surface only when the values on either side
    differ by a real amount, say a third of the probe spacing for a
    distance-like field.
