# Writing the specs of a part

Contents: 1 The part · 2 A characteristic · 3 Annotation words · 4 Where a callout points · 5 Measuring on the model ·
6 Criticality, requirements, verification · 7 A sensible set for a turned part

## 1 The part

```python
from mbd_define import Part, Spec, size, gdt, tex, thread, written, note, ref, basic, mass, general_profile, run

part = Part(pid="QC-101", name="Socket body", slug="socket_body",
            field=f,                                   # f(points (n, 3)) -> n values, negative in the material
            box=((-18, -18, -66), (18, 18, 0)),        # around the part, in the field's frame
            material="42CrMo4+QT, zinc-nickel plated", density=7.85,      # g/cm3, for the mass callout
            datums={"A": "pocket bore", "B": "mouth face"},
            frame="z = 0 at the mouth face, the port at z = -66",       # printed on the sheet: where the origin is
            end_view=True,                             # add the view along the axis (hex, bolt circle, slots)
            skip_edges=((-66.0, -50.0),), skip_r=11.0, # no edge lines on the thread (and inside r 11 in the end view)
            specs=[...])
run([part], "out", requirements={"REQ-001": "..."}, namespace="urn:myproject")
```

Frame: main axis on Z. The sheet shows the cut y = 0 with z horizontal (called `a`) and x vertical, +x up. All
anchors and measuring calls use this frame. If a part reads better turned end for end, turn the field, not the sheet.

The end view looks along -Z from the +z end and is drawn with y across and x up. Angles (`theta` in the measuring
calls) start at +x and turn towards +y. This decides how to turn a hexagon, a slot or a bolt circle in the field: a
hexagon with two flats square to x has flats at the top and bottom of both views, and its across-flats width is then
the height seen in the section. Turned by 30 degrees, the section shows the width across corners instead.

The box only has to contain the part. Keep it tight: the view scale and the ray count come from it.

## 2 A characteristic

Use the helpers. They set the kind and the usual defaults.

| Helper | For | Example |
|---|---|---|
| `size(key, text, desc, feature, nominal, (minus, plus), draw, measure)` | a toleranced diameter, length, angle | `size("BORE", "DIA {nominal} +0.018/0 BORE [A]", "Bore diameter (H7), datum feature A", "Bore", 12.0, (0.0, 0.018), ("dia", 14, 6, "b"), lambda m: 2 * m.rad(14, 4, 8), places=3)` |
| `gdt(key, kind, text, desc, feature, upper, draw=None, stack=None)` | a geometric tolerance | `gdt("RUNOUT", "runout", "CIRCULAR RUNOUT 0.03 \| A", "Body runout to the bore", "Body", 0.03, stack="BODY")` |
| `tex(key, desc, feature, ra, stack=None)` | surface texture Ra | `tex("BORE-TEX", "Bore texture", "Bore", 0.8, stack="BORE")` |
| `basic(key, text, ...)` | a basic dimension | `"BASIC {nominal} HOLE AXIS FROM B"` |
| `ref(key, text, ...)` | a reference dimension | `"({nominal})"` plus words |
| `thread(key, text, desc, feature, draw=None, stack=None)` | a thread designation, shown as written | `thread("THREAD", "G 1/4 A, ISO 228-1, FULL LENGTH", "Thread", stack="THREAD-DIA")` |
| `written(key, kind, text, desc, feature, draw=None, stack=None)` | kinds `load` and `count`, shown as written | `written("LOAD", "load", "38 N +/-4 AT LENGTH 12.0", "Spring load", "Spring", source="calc")` |
| `note(key, text, desc)` | a requirement in words, shown as written under the view | `note("MATERIAL", "MATERIAL: CuSn8, EN 12163", "Material")` |
| `note(key, text, desc, general=True)` | a note that only informs the reader; it gets a GT tag | `note("PROPOSED", "TOLERANCES AND FINISHES: PROPOSED, NOT REVIEWED", "Status", general=True)` |
| `mass(key)` | the mass, from volume and density | |
| `general_profile(key, 0.2, "A \| B")` | every surface without a callout | |

`{nominal}` in the text is filled from `nominal` with `places` decimals. Use it always: the drawn number and the
checked number are then the same number.

`tol` is `(minus, plus)`, both positive: H7 on 12 is `(0.0, 0.018)`, h7 on 20 is `(0.021, 0.0)`. Write the same
deviations in the text (`+0.018/0`, `0/-0.021`, `+/-0.05`).

`count=8` with `8X` in the text for a pattern. `measure` may return one value (one instance measured) or a list with
one value per instance. A list is the stronger check: its length must equal `count` and every value must match.

A thread as datum feature. The thread text is shown as written, so `[A]` inside it would be printed as plain
letters. Put a `size` callout on the major diameter with `[A]` in its text, and stack the `thread(...)` under it.

A note under the view has room for about 120 characters, and for about 55 when the notes stand in two columns (more
than four notes). A longer note makes all notes stand in one column; one beyond 120 characters stops the run. Split
it.

Words after the values ("BORE", "RING GROOVE FROM B") are drawn as a small second line under the callout. Keep them to
a few words; they set the width of the callout. "FROM B" is worth its space: it says what a length is measured from.

## 3 Annotation words

The text uses plain words for the symbols. The parser turns them into drawn symbols. Tokens are separated by
spaces; a datum reference is a bar and a letter, each with spaces around the bar.

| Meaning | Write | Drawn |
|---|---|---|
| Diameter, radius, spherical | `DIA 12.5 +/-0.1` · `R 3 +/-0.2` · `SDIA 5.000 +/-0.005` | ⌀12.5 ±0.1 · R3 ±0.2 · S⌀5.000 ±0.005 |
| Unequal tolerance | `DIA 23.000 +0.021/0` | ⌀23.000 with +0.021 over 0 |
| Limits, one limit | `DIA 12.00-12.05` · `DIA 9.25 MIN` | ⌀12.00-12.05 · ⌀9.25 MIN |
| Angle | `90 DEG +/-0.5` · `2X 45 DEG +/-1` | 90° ±0.5 |
| Count | `8X DIA 5.10 +0.05/0` | 8X ⌀5.10 |
| Basic | `BASIC 10.00` · `AT BASIC DIA 13.20` | value in a box |
| Reference | `(29.00)` | (29.00) |
| Datum feature | `[A]` after the size or the frame | datum letter in a box with its triangle |
| Feature control frame | `POSITION DIA 0.10 \| A \| B` | frame with the symbol, ⌀0.10, A, B |
| | `PERPENDICULARITY 0.05 \| A [B]` | frame, then datum feature B |
| | `CIRCULAR RUNOUT 0.03 \| A AT BASIC DIA 13.20` | frame, then "AT" and the boxed gauge diameter |
| | `PROFILE OF A SURFACE 0.2 \| A \| B` · `FLATNESS 0.05` · `TOTAL RUNOUT 0.05 \| A-B` | |
| Modifiers | `POSITION DIA 0.10 (M) \| A \| B(M)` · `(L)` `(P) 12` `(F)` `(T)` `(U) 0.1` | circled letter |
| Depth, counterbore | `DEPTH 5 +/-0.2` · `CBORE DIA 10 +/-0.2` | ↧5 ±0.2 |
| Surface texture | `TEXTURE MRR Ra 0.8` (removal required) · `TEXTURE Ra 1.6` | check mark with Ra 0.8 |

Geometric characteristics: POSITION, PROFILE OF A SURFACE, PROFILE OF A LINE, CIRCULAR RUNOUT, TOTAL RUNOUT, FLATNESS,
STRAIGHTNESS, CIRCULARITY, CYLINDRICITY, PERPENDICULARITY, PARALLELISM, ANGULARITY, CONCENTRICITY, SYMMETRY.

`mbd_callout.catalog()` lists every word with an example. To see how a text will be read before a full run:

```python
import mbd_callout as c
print(c.frame_text(c.frame("size", "DIA 23.000 +0.021/0 POCKET BORE [A]")))     # ⌀23.000 +0.021/0 POCKET BORE [A]
```

Kinds `thread`, `load`, `note` and `count` are not parsed: the text is shown as written. Use them for
`G 1/2 THREAD, ISO 228-1, 14.0 MIN FULL THREAD LENGTH`, spring loads, coil counts and material notes, where a
number with a hyphen or a slash would be mistaken for a limit.

## 4 Where a callout points

`draw` is in model coordinates: `a` is z, `x` is the height in the section. The last item is the side: `"t"` puts
the callout above the view, `"b"` below.

- `("dia", a, r, side)`: an arrow to the surface at axial position `a` and radius `r`, on the upper half for `"t"`
  and the lower half for `"b"`. It is only an anchor. The diameter sign comes from `DIA` in the text, so a width
  across flats uses the same anchor with a text without `DIA`: `"{nominal} 0/-0.27 ACROSS FLATS"`, with `r` half
  the width and the flats turned square to x.
- `("len", a0, a1, x0, x1, side)`: a length between the faces at `a0` and `a1`. The extension lines start at heights
  `x0` and `x1` (the radius of each face, negative for the lower half) and run out to a dimension line beside the
  view.
- `("pt", a, x, side)`: an arrow to the point `(a, x)`. For faces, holes, cones, and geometric tolerances that stand
  alone.
- `None`: no leader. The callout is listed under the view (notes, mass, general tolerance). A callout with `stack`
  also has `draw=None`.

Choosing the side. The leader is a vertical line from the callout to the anchor, so an anchor on the lower half with
side `"t"` would cross the whole part. Outside diameters and outside lengths go above with positive heights. Bores,
seats, grooves inside and their lengths go below, with negative heights, so the leader enters through the lower wall
and stops at the first surface it is meant for. Then count: if one side has many more callouts than the other, move
some lengths across, since a length reads equally well on either side.

Two anchors at nearly the same `a` are spread nine sheet units apart with a short kink at the arrow. More than three
at one place is a sign to stack them or to pick anchors along the feature.

A face square to the axis. The leader is vertical and so is the face, so the leader arrives along the line of the
face. Anchor it at the outer edge of the face on the callout's side (`x` = the face's outer radius, negative for
`"b"`). The leader then reads as the extension line of the face with the frame attached to it, which is a normal way
to attach a tolerance to a surface. Do not anchor it at mid height of the face, where the leader would lie on the
outline. A length whose extension line starts at the same face would lie on the same line: put that length on the
other side.

A stack takes one leader, drawn in the colour of its most critical member. Put the size first and its geometric
tolerances and texture under it.

## 5 Measuring on the model

`measure` gets an `mbd_geom.Meter` and returns the value that the annotation's nominal must equal. It finds surfaces
by sign changes of the field along a line.

| Call | Returns |
|---|---|
| `m.rad(z, r0, r1, theta=0)` | the radius of the one surface between r0 and r1 at height z. A diameter is `2 * m.rad(...)`. |
| `m.radial(z, r0, r1, theta=0)` | all surface radii on that ray, in order |
| `m.ax(r, z0, z1, theta=0)` | the z of the one face between z0 and z1 at radius r |
| `m.axial(r, z0, z1, theta=0)` | all faces on that line, in order. A groove width is `a[1] - a[0]`. |
| `m.arcs(r, z, material=True)` | angular widths in degrees of the material (or open) arcs on a circle: slots, windows, hex flats, counts |

`rad` and `ax` raise an error when they find no surface or more than one. That is deliberate: a measuring line that
grazes a second feature would otherwise return a plausible wrong number. Narrow the range.

`theta` turns the ray about the axis, in degrees. Use it to measure away from a hole or slot that lies on the cut.

An included cone angle from two radii:

```python
def cone_angle(m, a1, a2, r0, r1):
    return 2 * math.degrees(math.atan(abs(m.rad(a2, r0, r1) - m.rad(a1, r0, r1)) / abs(a2 - a1)))
```

A dimension to a gauge point on a cone: find where the cone has the gauge radius, for example by bisection on
`m.rad(z, ...) - gauge_r`, or measure the cone at two heights and interpolate.

A diameter at a sharp edge (a barb crest, a knife edge, the big end of a chamfer). A ray exactly at the edge finds
the surface or misses it by rounding. Measure the sloped surface at two heights a little away from the edge, find
the face that ends it with `m.ax`, and extend the slope to that face:

```python
def crest_dia(m, z1, z2, z_face, r0, r1):
    r_1, r_2 = m.rad(z1, r0, r1), m.rad(z2, r0, r1)
    return 2 * (r_2 + (r_2 - r_1) / (z2 - z1) * (z_face - z2))
```

Results. `matches`: within 0.005 (0.1 degree for angles) of the annotation. `differs`: fix the model or the
annotation. `no data`: the measuring call failed; its message is printed. `in limits` / `out of limits`: for MIN and
MAX annotations without a tolerance. `not evaluated`: no `measure`, as for geometric tolerances.

Take the nominal from the same parameter that builds the model (`P["bore_d"]`), not from a typed number. Then a
`differs` means a real modelling error, not a typo.

## 6 Criticality, requirements, verification

These follow the DMSC Model-Based Characteristics notation. They are plain strings; the drawing shows the criticality
in a chevron after the annotation and colours the callout by its level.

- `cc=(">CR:Z>",)`: level and category. Levels: `CR` critical, `MJ` major, `MN` minor. The category letter is the
  project's own code list; the hydraulic coupling used F fit, Z function, S safety, I interface, X material, W wear,
  L life, E environment, A assembly. The sheet's legend shows the levels only, so give the category list in the
  hand-over or on the page that shows the sheets.
- `pra=(("REQ-QC-003", "urn:project:requirement:QC-003"),)`: the requirement this characteristic protects. Give every
  critical characteristic one. The texts passed as `requirements=` to `run()` go into `mbd.json`, not onto the sheet.
- `vpr=("/CMM:100%/",)`: how it is verified and on how many parts. Examples: `/CMM:LAS:5,0/` (lot sample of 5, accept
  on 0), `/HAND:LAS:5,0/`, `/GAGE:"G 1/2 thread plug gauge":100%/`, `/PRBE:"Profilometer":LAS:5,0/`, `/CERT/`.

Tags: `PC001` upward in the order of the specs, `GT500` upward for general tolerances, basic and reference
dimensions. A new spec added later gets the next free number, so put it anywhere in the list; the existing tags do
not move.

## 7 A sensible set for a turned part

Not a rule, a starting point. For each part ask what locates it, what it must fit, and what must not fail.

- The locating diameter with its fit, as datum feature A; its texture stacked on it.
- The locating face, perpendicular to A, as datum feature B.
- Each other fit diameter with a runout to A stacked on it.
- Each functional length from B, and the overall length.
- Grooves: diameter, position from B, width.
- Seats and cones: the angle, the location at a basic gauge diameter, a runout at that same gauge diameter, texture.
- Hole patterns: size with count, position to the datums, the basic that locates the pattern.
- Threads with `thread(...)`, shown as written, stacked under the major diameter if the thread is a datum feature.
- Mass, material, finish and heat treatment as notes.
- `general_profile` for everything else.

Fifteen to thirty-five characteristics is normal for a part of this kind. A purchased standard part (ball, O-ring,
spring, retaining ring) needs three to nine: the sizes that matter to this assembly, the standard, the material.
