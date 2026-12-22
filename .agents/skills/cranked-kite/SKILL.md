---
name: cranked-kite
description: Model a tailless cranked-kite flying-wing aircraft (a kite planform whose trailing edge cranks inboard, with a blended center body, top inlet and buried exhaust) as nTop implicit fields from Python with Spline DF lofts, then convert it to native nTop notebooks with ntopcl, organise and verify the notebooks, and render them with Omniverse RTX. Use when creating or editing a cranked-kite planform model or a similar implicit-surface vehicle model.
metadata:
  release: external
---

# Cranked-kite flying wing in nTop (Spline DF loft method)

A cranked-kite planform is a tailless flying wing: a swept leading edge forms the nose of a kite, and the trailing
edge cranks forward and then aft, giving the wing its saw-tooth outline. The center body is blended into the wing,
the inlet sits on top and the exhaust is buried in a trough. The method below builds such a vehicle as nTop
implicit fields in Python and then turns it into native notebooks. It works for other blended vehicle bodies too.

A suggested project layout keeps field graphs in `model/`, build, convert and verify scripts in `tools/`, render
scripts in `render/` and source notes in `reference/SOURCES.md`.

## Workflow

1. **Reference first.** Scale the three-view to the published length and span before you read profiles from it.
   Write the target dimensions down and record the sources. Set the planform from a few numbers: leading-edge sweep,
   crank stations, trailing-edge sweep of each segment, root chord and semispan.
2. **Outer mold line as a few primary lofts.** Each loft is a Spline DF section whose control points are smooth
   guide functions along the loft direction: few control values with cubic interpolation. Many traced keys ripple
   in a zebra check.
3. **Check** with sign checks, model-against-target dimensions and zebra previews after every surface change.
4. **Parts:** panels, doors, control surfaces (elevons on each trailing-edge segment), structure and systems, cut
   from the OML with plan-view Spline DF outlines.
5. **Mesh and preview.** Check that no body is empty or clipped by its bounding box.
6. **Freeze the geometry**, then write recipes and convert them with ntopcl, organise the notebooks and verify a
   few bodies natively.
7. **Render** with plan-projected textures in Omniverse RTX.

## Surfacing rules

- An airfoil is **two open curves**: the upper surface travelling aft and the lower travelling forward. The wing is
  `max(upper, lower, x - x_te, |y| - semispan)`. A single loop flips sign behind the trailing edge.
- **Blend on each side, then intersect.** Never smooth-union against a loft that has been bounded at the chine
  (`max(loft, -z)`), because that inflates thin edges. Use:
  `upper = sminq(sminq(sminq(wing_upper, ramp), deck), hump)`, `lower = sminq(wing_lower, belly)`,
  `body = max(upper, lower, x - x_te, |y| - semispan)`.
- Crown sections that submerge must keep a **small positive rise**, or they invert and poke through.
- Surfaces that must agree **share one guide** (for example the exhaust passage and the trough floor).
- Bound internal air paths (ducts, nozzles) by the skin's **inner offset**.
- Where sources disagree, pick one and document it.

## Parts and meshing rules

- Split panels along **plan-view outlines** with a constant gap (10 mm). Don't split by height above a surface,
  which gives ragged gaps where the surfaces are tangent.
- Thin trims are a **band around a face** (constant distance on each side), not an intersection of shallow regions.
- Paired parts go through one helper that substitutes **|y|**.
- Relax preview meshes at sharp `max` cuts (neighbour averaging plus Newton reprojection, 3 iterations).
- Label internal structure and systems as **representative** unless they are sourced.

## nTop CLI rules

- `ntopcl convert recipe.json out.ntop` is single-threaded and slow: 2 min for one body, 12–45 min per section
  notebook, about 95 min for the full model. The cost follows the number of variables, so convert section by section.
- Run batches at **idle priority** and **stagger the starts**. An exit of -1 with "Logout failed" after the file is
  written is a licence quirk, so validate the file instead. 0xC0000409 aborts happened when 8 jobs started in the
  same second.
- Check `ntopcl --version` before a long batch, so the deliverable is stamped with the installed release.
- A converted notebook has no display records. A display script can write the
  sections, collapse rows, visibility, colours and camera without changing the block graph. They compare the graph
  before and after.
- Verify by meshing a body in nTop and evaluating the host field at the native vertices. |field| should be far below
  the mesh tolerance. Use a 4 mm tolerance: 1.5 mm gives meshes of hundreds of MB.
- A GUI started from an agent shell doesn't paint. Use `ntopcl -s` and the nTop log for headless checks, and ask a
  person to open one file.

## Rendering rules (Omniverse RTX)

- Use one plan-projected texture each for the upper and lower side, assigned by the sign of the normal's Z.
- Use a sky dome, a sun aligned with the dome and a sea plane 1100 m below. Start from sun 2500 and dome 420.
- Real-time RTX mode works; path tracing gave black frames.
- Delete the target PNG before each capture, and re-shoot frames that are byte-identical to the previous one.
- Batch CPU load starves the shader compile. Render at high priority with `--timeout`.

## Tooling quirks

- The evaluator needs CUDA torch tensors.
- Write edit scripts to files, not long heredocs.
- On Windows, never let two processes redirect to the same log file.

## Origin

Adapted from Bradley Rothenberg's implicit modeling work in a private aircraft trade study. Project names, file
paths and model-specific data were removed.
