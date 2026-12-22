# What each edit looks like

These are edit recipes, not verified writers — see the top-level "before trusting any
of this" warning in [SKILL.md](../SKILL.md). Round-trip and reopen in nTop after any
real edit before trusting it.

## Camera

Goal: given a world-space bounding box (in metres) you want framed, write both
`orthoState` and `perspState` in the `viewport` chunk's `currentPositions[0]`.

1. **Pick a view direction** — a unit vector, e.g. `(-1, -1, -1)/sqrt(3)` for an
   isometric view, or an axis-aligned vector for a front/top/side view.
2. **Compute the eye point.** Take the bbox center, then move along the *negative* view
   direction by a distance that clears the box — the box's diagonal length is a safe
   starting distance, scaled up if the result still clips. `eyePoint = center -
   viewDirection * distance`.
3. **Build the orientation quaternion** from the view direction and `worldUp = (0, 0,
   1)`: derive a right vector as `viewDirection × worldUp` (normalized), an orthogonal up
   vector as `right × viewDirection`, then convert that right/up/viewDirection basis to a
   quaternion the same way any look-at-to-quaternion conversion does. Any standard
   look-at/rotation-matrix-to-quaternion routine works here — nTop's `orientation` field
   is a plain quaternion, not a custom encoding.
4. **Size the ortho frustum.** Project the bbox's eight corners onto the view plane
   (the plane through `eyePoint` perpendicular to `viewDirection`, using the `right`/`up`
   basis from step 3) and take the min/max extent along each axis, plus a margin (10-20%
   is reasonable) so the framed geometry isn't touching the viewport edge. Write those as
   `left/right/top/bottom`. Set `nearClip`/`farClip` to bracket the eye-to-box distance
   with generous margin on both sides.
5. **Set `pivotDistance`** to the eye-to-center distance from step 2, and `isPersp` to
   whichever of ortho/perspective you intend to open in (write both states regardless;
   nTop keeps both and switches between them).
6. Write the same values into both `orthoState` and `perspState` unless you specifically
   want them to differ.

No live nTop involved — reopening the file afterward just shows the framed view.

## Visibility / colour / transparency

On nTop 6.6+ with the notebook open, don't edit the file for these: `set_block_visibility()`,
`view.set_color_rgb()` (alpha sets transparency) and `view.set_display_style()` do it live,
and the changes are saved with the notebook (see `ntop-view-api`). The file edits below are
for older builds or for files you can't open.

Walk the `view` chunk's entries, match each by its integer `id` against `code[].id` in
the owning block group's `main → fn` chunk (use `code[].name` for a human label), and set
`visible`, the `color` attribute, or `transparent` + `opacity` (plus their mirrored
`attributes` entries — the `view` entry and its `attributes` list both carry
colour/transparency state, keep them consistent) directly. Reversible and batchable,
unlike a one-way isolate call.

## Display style

Same walk as above: find the body's `view` entry by integer `id`, then in its
`attributes` list set the entry named `display_style` (id 22) to `0` (diffuse), `1`
(shiny plastic) or `2` (brushed metal). There is no top-level mirror field for it, so
this is the only place to change. Leave `display_mode` (id 11) alone; its meaning isn't
known. **Verified on nTop 6.4.3:** rotating the three values by changing one digit each
(file size and chunk table unchanged) opened cleanly via `notebook.open_notebook()`, and
a screenshot showed each sphere in its new style. Only same-length edits have been tried.
Before nTop 6.6 the live API couldn't do this (checked on 6.4.3). From 6.6,
`view.set_display_style()` does it live, with the same three names.

## Sections

Reorder the root block's `inputs` to group members by target section, rewrite
`sections.decorations` / `poles` to match, and remap every `open`-chunk path whose
embedded index changed. This is also the only known way to rename, add, or remove a
section at all — there's typically no live API call for any of that.

Do all three of sections/visibility/colour in one pass if you're doing more than one —
driven by a small layout spec (which body goes where, what colour, what section) is a
reasonable structure, checked against your own build's actual chunk layout rather than
assumed from this reference.
