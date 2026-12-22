---
name: ntop-modeling
description: Modeling judgment for geometry built through the nTop Notebook API — build order, booleans and blends, overlap tolerances, checking shape by probing the field, porting GLSL/SDF formulas to field blocks, and making existing sketches parametric. Use when planning, building or checking geometry through the API.
metadata:
  release: external
  audience: public
---

# Building geometry through the nTop Notebook API

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

This skill is judgment: what order to build things in, how to sequence booleans and
blends, and how to check the geometry is actually right. The API underneath it (getting a
console, block ids, variables, wiring, units, lists, build state, recipe import) is
`ntop-notebook-api`; load it first, every call below assumes it. Single blocks that give
a wrong shape or number with no error are in [block behaviours](references/block-behaviours.md):
look a block up there the first time you use it.

**The one API rule worth repeating here:** the moment a computed block's output feeds more
than one input, wrap it in `add_variable()` and reference the variable id downstream,
never the raw block id. A plain block wired twice silently loses one connection, and the
failure surfaces much later, on an unrelated node.

## The build loop

1. **Look up identifiers before you write any code**, per `ntop-notebook-api`'s "Finding
   blocks". Don't spend a console round trip finding out a string was wrong.
2. **Keep a reusable build in one source file or module**, not an unrecorded chain of ad
   hoc console sends. Execution can still run in bounded batches.
3. **Design for the fewest blocks**, especially at top level: lists and custom blocks
   rather than flat copies (`ntop-notebook-api`'s "Keep the block count low"). Hide
   intermediates as you add them, wrap bulk edits in `paused_updates()`, and follow
   "Long-running calls" for anything that may run past a minute.
4. **Before a long build, check for empty inputs** with `summarize_graph.py`. An unwired
   required input stays `e_DIRTY` silently, and waiting on it wastes the whole build.
5. **Verify numerically.** `e_DIRTY` means **unbuilt**, not error; `e_FAILED` means
   **error**. Neither a missing error nor an existing numeric output establishes a
   correct result. When the shape itself is in question, add the checks under "Verifying
   geometry".

## Worked examples

[examples/](examples/README.md) holds notebooks built and numerically verified through
this workflow, each with its recipe JSON. Read an example's recipe before explaining or
imitating it.

## Field modeling

For geometry defined as field math rather than primitives — porting a GLSL/paper
signed-distance function, drafting a cast part, or any custom `real_field` that should
become a body — see [field modeling](references/field-modeling.md): the GLSL-to-block
mapping, constants in field inputs, the `body` property that turns a field into an
implicit, and checking the port against the source formula.

## Parametrizing an existing sketch

For "make these curves parametric" on curves already in the notebook, see
[parametrizing sketches](references/parametrizing-sketches.md). It covers reading the
original control points, telling deliberate creases from tangent joins (ask the user
when it's ambiguous), choosing design-intent parameters that keep the shape family,
driving the existing point blocks so downstream ids survive, and checking that the
defaults reproduce the original.

## Modeling principles

- **A boolean'd-away body never really leaves the graph.** Implicit geometry is a
  composed function evaluated on demand, not a baked mesh: a body removed by a subtract
  or intersect still exists inside the composition, and can resurface under a later
  offset that reaches back into the region it used to occupy. If geometry looks wrong
  only after an offset downstream of a boolean, suspect a "removed" body before the
  offset math.
- **Blend at the boolean, don't fillet after.** A rounded or chamfered blend on the
  union or subtract itself is the smooth transition; rounding over a sharp seam
  afterwards works on the wrong representation and won't compose the same way under an
  offset. Chamfers too: use the Chamfered blend type on the boolean that forms the edge.
  Large blends also grow convex outlines away from the seam, so keep them small where the
  outline matters.
- **Identical zero surfaces can hide different fields.** A sharp and a smoothed boolean
  can look the same at the surface but diverge as soon as anything downstream offsets
  them: sharp corners stay sharp, blended ones round further. A boolean left at its
  default blend type with radius 0 is one case (right surface, not an exact `min`/`max`),
  so use Sharp booleans for anything that later reads field values.
- **Not every valid implicit is a distance field.** Stretching a body by remapping its
  coordinates, scaling it, or writing a field by hand keeps the right surface but changes
  the field's gradient. Offsets and shells measure "distance" in field units, so they come
  out distorted wherever the gradient length isn't 1. Check it (see "Verifying geometry")
  before you offset or shell such a field; the `non_sdf_example` in
  [examples/](examples/README.md) shows the effect.
- **Fix field quality in the field, not by meshing.** Meshing a body and importing the
  mesh back as an implicit gives a clean distance field, but it's slow, loses sharp
  detail at the mesh size, and cuts the notebook's link to its parameters. Look for a
  field-only construction first: a remap that shifts or scales a field back to unit
  gradient, a different partner field in a blend, or a boolean order that never makes
  the bad field. Use the mesh round trip only when no field construction exists, and
  say so.
- **Overbuild, then trim last.** Make intersect and trim operations the final step:
  build tool bodies oversized and cut them down at the end rather than sizing them tight
  up front.
- **Overlap boolean tools, don't butt them flush.** A tool face coincident with the
  target's face gives the evaluator two zero surfaces in one place: false surface noise
  right at the cut. Wherever a tool is sized to exactly match the target along some axis
  (a through-hole as tall as its block), extend it past the face at both ends, by at least
  as much as any offset you plan downstream of that boolean.
- **Bodies consumed together need the same care.** When two bodies are used together
  downstream (fluid and solid domains, parts of a multi-body export, a body and the region
  that selects its boundary), any face they share in one plane is a coincident zero
  surface, and the failure usually names something else. Deriving one from the other
  (`solid = blank - fluid`) keeps the shared interior consistent, but not faces where both
  bodies *end* in the same plane, like a port and its boss starting at the same Z. A flush
  face looks like the clean CAD answer, and that is the trap: stagger the ends so one body
  clearly protrudes. Voxel and CFD specifics are in [block behaviours](references/block-behaviours.md).
- **Don't taper a feature to zero against another surface.** A rib or boss that thins to
  nothing where it meets a wall leaves a grazing end that a smooth union turns into a bump
  on the wall. Give the feature its full section to the end and trim it with a plane, or
  stop it short with a rounded end.
- **Keep geometric calculations in nTop.** Build points and dimensions from math blocks
  off a notebook variable rather than computing coordinates outside nTop and passing raw
  values: the point of scripting a build is a notebook that stays parametric after the
  script exits.
- **Evaluate with coarse meshes.** For clearance checks, volumes and previews, use
  adaptive tets at a coarse size, never a fine `implicit_to_mesh`; the fine mesh can take
  minutes and isn't needed to answer "does this clear?".

## Verifying geometry

Build-state checks confirm a graph is wired and built; they don't confirm the *shape* is
right. Add these when the feature itself is what's in question. Probe with
`batch_probe.py` (`ntop-notebook-api`), one feature at a time to localise failures.

- **Probe the predicted surface, not the volume or bounding box.** Read the body's field
  at the exact points the design predicts: about 0 on the surface, the right sign on each
  side (confirm the sign on a known-solid and a known-void point first). A volume can
  match its target while a chamfer is visibly the wrong size (removed volume can scale
  roughly linearly with blend radius), and a bounding box reading can be impossible. Only
  the field at the predicted location catches these.
- **Check the gradient length before an offset or shell:** near the surface it should be
  about 1. Values well off 1 mean the offset or shell will be scaled by that factor there.
- **Check for coincident faces between bodies that will be consumed together.** At every
  place two bodies meet or end together (port mouths, end caps, mating faces), probe
  *both* bodies at the face center. If both read about 0 (|f| below roughly a tenth of
  the smallest downstream resolution: cell size, mesh size, offset), the surfaces
  coincide: stagger one before building anything that consumes both. This takes seconds;
  finding the same problem from a downstream mesher error can take hours.
- **Watch for zeros that don't cross.** A field can be exactly 0 on a whole sheet without
  changing sign across it: `min(a, −a) = −|a|` is zero where `a` is and negative on both
  sides, and any min/max composition of a field with its own negation, or two bodies whose
  faces touch exactly, can do the same. On a probe grid these sheets look like surfaces
  that aren't there. When you classify probes by sign or find surfaces by sign changes,
  keep the points off round coordinates (where the sheets tend to sit), decide what an
  exact 0 counts as and apply it everywhere, and count a sign change as a surface only
  when the values on either side differ by a real amount (say a third of the probe
  spacing for a distance-like field).
