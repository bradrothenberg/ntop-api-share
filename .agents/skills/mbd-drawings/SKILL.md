---
name: mbd-drawings
description: Make clean model-based-definition (MBD) drawing sheets from an implicit model - one SVG sheet per part with a true hidden-line section and end view, GD&T callouts drawn with ASME Y14.5 symbols, DMSC MBC tags and criticality, every dimension checked against the model, and revision control. Use this whenever the user asks for MBD, PMI, a model-based definition, GD&T callouts, a part drawing or drawing sheet, a "drawing with tolerances", a bill of characteristics, or wants an existing generated drawing cleaned up or revised after a review - also when they only say "add drawings for each part" of an ORCA, nTop or other implicit/SDF model. Do not use it for sketches, renders, exploded views or diagrams that carry no tolerances.
metadata:
  release: external
  audience: public
---

# MBD drawings

This skill makes a drawing sheet per part from two things: an implicit model of the part, and a list of its
characteristics (each dimension, tolerance and note). The scripts do the geometry, the check, the bookkeeping and the
layout. Your work is the engineering part: which characteristics the part needs, what they are measured from, and
where each callout points.

The method came out of a real review. A first set of generated drawings went to an experienced reader, whose reply was
that the drawing was messy, the section view and visible lines were poor, and a runout on a cone had no gauge point.
Each rule below removes one of those faults. When a rule seems fussy, that is why it is there.

## What you get

- `out/mbd.json`: every characteristic with its tag, UUID, parsed annotation, limits, criticality, requirement,
  verification plan, and the result of the check on the model.
- `out/outlines/<slug>.json`: the section outline, the visible edges behind the cut, the end view.
- `out/drawings/<slug>.svg` (and `.png`): the sheet. Geometry in black, the definition in colour by criticality
  (orange critical, blue major, grey the rest), a title block with the nTop logo
  and the revision, notes under the view.
- `definitions/<part number>.rev<letter>.mbd.json`: the stored definition. Tags and UUIDs are read back from it, so
  they stay the same every time the model is rebuilt.

The SVG carries `data-tag` on each callout and leader, so a page can link a callout to a table row.

## Workflow

Use a Python that has numpy and scipy (the ORCA Python has both). Put `scripts/` on `sys.path`, or copy the
modules beside your own code if the project should stand alone.

1. **Get a field for each part.** A callable `f(points)` that takes an (n, 3) array and returns n values, negative in
   the material. For an ORCA body, `references/orca.md` has the sampling function; for a numpy model it is the
   function itself. Put the
   part's main axis on Z. The section is the plane y = 0, so turn the part so that plane cuts the features worth
   seeing (a hole on the cut is drawn as a hole; a hole beside it is not drawn in the section at all).
2. **Write one `Spec` per characteristic** and one `Part` per part. Read `references/writing-specs.md` first: it has
   the annotation words, the callout anchors and the measuring functions. `examples/flanged_bushing.py` is a complete
   part in 120 lines; start from a copy of it.
3. **Run `mbd_define.run(parts, out_dir, ...)`.** It prints one line per part and one line per characteristic that
   does not agree with the model. Fix every `DIFFERS` and `NO DATA` before drawing. They mean the annotation and the
   geometry disagree, or the measuring line misses the feature, and the sheet would show a number the model does not
   have. The stored definitions go to a folder `definitions` beside `out_dir` (pass `definitions=` to put them
   elsewhere). Keep your outputs in the project, not in this skill's folder.
4. **Draw:** `python scripts/mbd_drawing.py <out_dir>`.
5. **Look at every sheet:** `python scripts/mbd_shots.py <out_dir>/drawings/*.svg`, then open each PNG. This step is
   not optional. A sheet can pass every check and still point a leader at the wrong surface. Use the list under
   "Check each sheet". The first picture can take a minute or two while the browser starts; later ones take seconds.
6. **Report honestly.** Say how many characteristics match the model, how many cannot be checked on a nominal model,
   and that tolerance values you chose are yours. See "What to say about the result".

The hidden-line step takes the time: about 20 to 250 s per part at the default 2400 pixels, more for a slow field.
Run a long build in the background and use `only={"slug"}` to redo one part.

## Rules for a clean sheet

**The views come from the model, never from a guess.** `mbd_geom.visible_edges` casts rays through the field and
draws an edge where the surface ends, where one surface hides another, and where the surface direction turns by more
than 14 degrees. Do not add edge lines by hand or by rule ("a circle at every corner of the outline"): a reader spots
a line that the part does not have, and stops trusting the sheet.

**One straight leader per callout.** The layout puts each callout text beside the outer end of its own vertical
leader, and steps the texts away from the view. No leader crosses a text or another leader. A leader does cross the
dimension lines that lie between its text and the view; that is normal on a drawing, and a few crossings read well.
You do not route anything; you only choose `"t"` or `"b"` for each callout. Put outside features above and inside
features below, and keep the two sides about equal in count, because each side is as tall as its busiest half. If
one leader crosses three or more dimension lines, move its callout or one of the lengths to the other side.

**Group what belongs to one feature.** A geometric tolerance or a surface texture on a feature that already has a size
callout takes `stack="<that key>"` and no `draw`. It is drawn under the size, on the same leader, as on a
conventional drawing. Twenty separate leaders read as noise; eight leaders with stacks read as a drawing.

**Say where a tolerance on a cone or a taper applies.** A runout, a location or a diameter on a conical surface means
nothing without the place where it is taken. Give it a gauge point: the basic diameter that locates the cone, written
`AT BASIC DIA 13.20`, and use the same basic diameter in the dimension that locates the cone along the axis. This was
the reviewer's one GD&T finding, and it applies to seats, chamfers used as stops, tapers and spherical lands.

**Every part needs its datums and a general tolerance.** Mark the datum features in the annotation (`[A]`, `[B]`) on
the features that locate the part in its assembly, and add `general_profile(...)` so that every surface without a
callout still has a requirement. Without it most of the model is undefined, which defeats a model-based definition.

**Do not over-define.** A callout is for a feature that matters to fit, function or safety. Give criticality
(`>CR:Z>`, `>MJ:F>`) only where a failure has that consequence, and link the critical ones to a requirement. A sheet
where everything is critical tells the reader nothing.

**Every drawing carries the nTop logo.** `mbd_drawing.py` puts it at the top left of the title block, so there is nothing
to add for a sheet made here. For an engineering drawing made another way (a PDF canvas, a matplotlib figure, a CAD
template), take the same logo from `scripts/ntop_logo.py`: `svg()` for SVG, `on_canvas()` for a reportlab canvas,
`segments()` for anything else. Put it once per sheet, in the title block, black on white. The outlines in
`assets/ntop-logo-black.svg` are the official ones. Never redraw, recolour, stretch or crop the logo, and never set
the name in a font instead. Keep a quarter of its height clear on every side. Leave it off only when the user says so,
for example for a sheet that goes into another company's drawing format.

**Leave a thread out of the edge lines.** A modelled thread seen in a view gives hundreds of short lines. Put its
axial range in `Part.skip_edges` and let the thread callout carry it. A thread modelled as a plain cylinder is drawn
as a plain cylinder: the sheet has no conventional thread symbol. Give it a `thread(...)` callout and a note with
`general=True` that says how the thread is modelled, so the reader does not take the cylinder for the part.

## Revisions

While you are still writing the specs, leave `released=False`. The title block then says DRAFT, edits are free, and
tags stay with their keys from run to run. A draft that has lost specs along the way has gaps in its tag numbers; if
nobody has seen it yet, delete that part's file in `definitions/` once and run again to number it cleanly. Never do
that after a release.

Set `released=True` in the run that produces the sheets you hand over, to the user or to anyone else. A definition
that someone has seen is a released definition. From then on a change needs a new
revision. Give the part `revision="B"` and `changes=(("KEY", "what changed and why"),)`. The run then writes a new
file, keeps every tag and UUID, and records the change in the history; the title block shows the new letter. If the
content changes with the same letter, the run stops and says so. That stop is the point: a tag that silently changes
meaning breaks every inspection record that uses it.

Keep the old revision files. They are the history.

## Check each sheet

Open the PNG of every sheet and look for these, in this order:

- The section and the end view look like the part. No spikes, no stray short lines, no missing bore or hole.
- Each arrow touches the surface its callout names. A leader to an inside feature runs through the hatched wall;
  that is acceptable, but it must end on the right surface.
- A callout on a face square to the axis ends at the edge of that face, and no extension line of a length lies on
  the same line on the same side (see "Where a callout points" in `references/writing-specs.md`).
- No leader crosses three or more dimension lines.
- Each length has its two extension lines on the faces it is measured between.
- Every datum letter used in a feature control frame is defined on some feature of the same part.
- Every tolerance on a cone has its gauge point.
- The nTop logo is in the title block, whole, undistorted and clear of the lines and texts around it.
- The title block has the right part number, revision, material and datums.
- Nothing overlaps. If the run stops with "the callouts do not fit on the sheet", shorten the words after the values,
  move callouts to the other side, or stack more of them. If it stops with "the note is too long", split the note.

Fix what you find in the specs or the model and run again. Do not edit the SVG by hand: the next run would undo it.

## What to say about the result

A nominal model has no form error, so geometric tolerances, surface texture and notes cannot be checked on it. Report
them as "not evaluated", not as passed. The check proves one thing: each annotated number agrees with the geometry.
It says nothing about a manufactured part.

If you chose the tolerances, fits, finishes or materials yourself, say so in two places. On the sheet, add a note
with `general=True`, for example `note("PROPOSED", "TOLERANCES, MATERIAL AND FINISHES: PROPOSED, NOT REVIEWED",
"Status of the values", general=True)`. In the hand-over, list which values are yours in plain words. A generated
drawing looks finished, and a reader will take it for a reviewed one unless told. Recommend a review by someone who
inspects parts before anything is made from it. Say also what you assumed about the part where the request left it
open (which face seals, which diameter locates), because the datums follow from that.

The sheet's legend shows the criticality levels only. The category letters you used and the text of each requirement
are in `mbd.json`; give both in the hand-over or on the page that shows the sheets.

## Traps

Read `references/traps.md` when a view looks wrong or a measurement fails. The three that cost the most time:

- Where two faces of a CSG recipe coincide, the field touches zero with no material there. The scripts handle it, but
  a field that is not close to a signed distance (a blend, a scale, a twist) needs `mbd_geom.LIPSCHITZ` set to its
  largest slope, or rays step through thin walls.
- A measuring function that returns the wrong count of surfaces raises an error on purpose. Narrow its range until it
  sees one surface.
- Annotation words are parsed. A number followed by a tolerance becomes a dimension, so "ISO 228-1" inside a size
  text is read as a limit. Keep standards and thread designations in kinds `thread` or `note`, which are shown as
  written.

## Scope

The sheet is a section on y = 0 plus an optional end view, with callouts above and below the section. That suits
turned and bored parts, fittings, bushings, housings and rings. A part that needs three views, an auxiliary view or a
detail view at a larger scale is beyond these scripts: say so, and use this skill for the definition, the check and
the store while drawing the extra views another way.

## Files

- `scripts/mbd_define.py`: `Spec`, `Part`, the helpers `size gdt tex thread written note ref basic mass
  general_profile`, `run()`.
- `scripts/mbd_geom.py`: `Meter` (measuring), `section`, `end_view`, `visible_edges`, `tidy_edges`, `volume`.
- `scripts/mbd_callout.py`: annotation text to drawing segments; `catalog()` lists every word it knows.
- `scripts/mbd_drawing.py`: the sheet. `draw(part, out_dir)` gives the SVG for a page; `CSS` is its style.
- `scripts/ntop_logo.py`, `assets/ntop-logo-black.svg`: the nTop logo, for these sheets and for drawings made another way.
- `scripts/mbd_shots.py`: PNG of each sheet with headless Chrome or Edge.
- `examples/flanged_bushing.py`: a complete worked part with a numpy field.
- `references/writing-specs.md`: annotation words, anchors, measuring, criticality and verification notation.
- `references/traps.md`: what goes wrong and how to tell.
- `references/orca.md`: the field of an ORCA body, and notes for other kernels.
