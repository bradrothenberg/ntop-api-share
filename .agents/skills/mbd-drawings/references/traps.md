# Traps

Each of these cost real time on the first project. Symptom first, then the cause and the fix.

## Views

**A spike or a short stub on the section outline, at a face where two features meet.**
Two faces of the CSG recipe coincide there, and the field is exactly zero on a patch with no material behind it (for
example a collar cut back to a hexagon at the same z as the collar's own face). `section` counts a field value of
zero as outside and `_cast` only accepts a hit when the field goes negative just behind it, so this is handled. If it
still shows, the field has small noise around zero there: move one of the two faces by a hair in the model.

**Terraces of false lines beside a flat, or a dashed line along a wall.**
Rays that graze a wall flicker between hit and miss. The hit test needs the field below minus a twentieth of a pixel
one pixel behind the surface, which passes rays within about three degrees of a wall. If a field is steeper than
`LIPSCHITZ` says, rays also step through thin walls and the far side shows through: measure the slope (sample the
gradient magnitude on a grid near the surface, take the maximum) and set `mbd_geom.LIPSCHITZ` a little above it. A
sinusoidal thread on an exact distance measured 2.25; the default is 2.6.

**Dashed lines where two real edges lie a pixel or two apart.**
The edge mask is closed (3 x 3) before thinning for this reason. If lines still break up, raise `pixels` in `run()`.

**Hundreds of short lines on a thread.**
Put the thread's axial range in `Part.skip_edges`. In the end view the same range is applied inside `Part.skip_r`, so
set that to just over the thread's major radius or the outline of a hex or flange at that height disappears too.

**Short edge pieces that end in the open (closed end coils of a spring).**
An edge fades out where two surfaces part slowly. `tidy_edges` drops lines shorter than 0.3 of the view with a loose
end. A real edge always ends on the outline, on another edge or on itself. If a real line goes missing, its end
stops short of the outline: raise `tol` in `tidy_edges`.

**A hole or slot is missing from the section.**
It is not on the plane y = 0. Turn the part about its axis in the field so the feature lies on the cut, or show it
in the end view.

**The run takes many minutes.**
Time goes into the ray casts: about 6 million rays per view at 2400 pixels, each up to some hundreds of field calls.
A field that is slow per point (many primitives in a Python loop) dominates. While iterating on specs, pass
`pixels=1200` to `run()`, and go back to 2400 for the sheets you keep.

## Measuring

**`ValueError: 2 surfaces between r ... and ...`.**
The measuring ray crosses a second feature. Narrow `r0, r1` or `z0, z1`, or turn the ray with `theta` away from a
hole on the cut.

**`differs` by the size of a chamfer or a radius.**
The ray sits on the chamfer. Move it to the cylinder or the flat.

**`differs` on a pattern count.**
`m.arcs` counts runs on a circle; a circle that touches the edge of the features gives split runs. Move the radius
to the middle of the feature.

**A value from a sum (a stack-up, a spring load) has no surface to measure.**
Use `source="calc"` and keep the calculation in the project; the status is then "from a calculation". Do not fake a
measure function that returns the nominal.

## Annotation text

**A standard or thread designation turns into a dimension with limits.**
"228-1" matches the limit pattern. Use kind `thread` or `note` (shown as written), or keep the designation out of
parsed kinds.

**Two datums come out as text.**
Each needs its own bar with spaces: `| A | B`, not `|A|B` and not `| A B`.

**A basic gauge diameter is drawn without its box.**
`BASIC` must come directly before the value or before `DIA`: `AT BASIC DIA 13.20`.

**A text is stretched or squeezed on the sheet.**
Widths are computed at 0.6 of the font size per character and set with `textLength`, so the layout does not depend on
the viewer's font. A character much wider than that (a circled letter, an emoji) will look squeezed: draw it as a
symbol, as the modifiers are, or avoid it.

## Layout

**"The callouts do not fit on the sheet".**
An outer callout's text is wider than the room beside its leader even after the view has moved and shrunk. Shorten
the words after the value, stack a tolerance under its size, or move a callout to the other side.

**One side is a tall staircase and the other is short.**
Each callout that reaches over an earlier leader stands one step farther out, so a side with fourteen callouts is
about seven steps tall. Balance the sides and stack more.

**"The note is too long for the sheet".**
A note under the view is wider than the space beside the title block (about 120 characters). Split it into two
notes. A note wider than one column (about 55 characters) is drawn, but all notes then stand in one column.

**`mbd_shots.py` takes minutes or gives no picture.**
A cold browser start with a new profile can take two minutes. The script waits 300 s, tries twice and prints what
the browser said. If it still fails, set `CHROME` to another browser (Edge works) or raise `mbd_shots.TIMEOUT`.

**A leader crosses the whole part.**
The anchor is on the far half for its side. Use a negative height with `"b"`, a positive one with `"t"`.

## Revisions and the store

**`... is released and its definition changed`.**
Intended. Raise the revision letter and list the change in `Part.changes`.

**Tags changed after a rebuild.**
The definitions folder was deleted or the part number changed. The tags live only in
`definitions/<part number>.rev<letter>.mbd.json`: commit that folder with the model.

**The same model in two projects gets the same UUIDs.**
Pass a `namespace` of your own to `run()`.

## Working method

**A long Python snippet in a shell heredoc fails on quoting.**
Write the script to a file and run the file.

**Fixing the picture instead of the cause.**
Do not edit an SVG or delete lines from an outline file by hand. Fix the field, the spec or the script and run again,
or the next build brings the fault back.
