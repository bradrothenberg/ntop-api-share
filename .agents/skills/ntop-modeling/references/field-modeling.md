# Building geometry from field math

How to turn a signed-distance function written as code (a GLSL/Shadertoy `sdXxx`,
a paper's formula) into a notebook of scalar and vector field blocks, ending in an
implicit body. Observed on 6.2.0-rc, porting Inigo Quilez's `sdLink` — the finished,
commented notebook is the [`sdf_chain_link` example](../examples/recipes/sdf_chain_link.json)
(read the recipe; the `.ntop` sits beside it).

## Start from a position field

Everything hangs off a `vector_field` of the coordinates — a
`vector_field_from_components<real_field,real_field,real_field>` with expressions `x`,
`y`, `z` (length units), wrapped in a variable named `p`. Its properties do the
swizzling for you, no extra blocks needed:

| GLSL | `p` property | Type |
|---|---|---|
| `p.x`, `p.y`, `p.z` | `x`, `y`, `z` | `real_field` |
| `p.xy`, `p.yz`, `p.zx` | `xy`, `yz`, `zx` | `vector_field_2d` |
| `length(p)` | `length` | `real_field` |

A `vector_field_2d` has `length`, `x`, `y` the same way, and property chains work
(`connect_block_property('p', 'zx.length', ...)` for `length(p.xz)`).

**The console can't type `p`'s expressions in, so import it, or build its components
with the expression block** (see "The expression block" below: `x`, `y` and `z` as
three expressions). For one coordinate alone, the `body` property of a
`plane_from_normal` at the origin with normal +X is the field x (likewise y, z).
Otherwise, import a minimal recipe
containing only `p` (`notebook.import_recipe(path)`; it lands as variable `p`), then
build everything else live. Copy the `p` entry from the
[`sdf_chain_link` recipe](../examples/recipes/sdf_chain_link.json) (a
`vector_field_from_components` with expressions `x`, `y`, `z`, length units) into a
recipe whose `body` holds only that variable.

## Line-by-line mapping

Translate one expression per block chain and wrap each named intermediate in a
variable called what the source calls it (`q.y`, `d_xy`). The notebook then reads like
the source, and the fan-out rule is satisfied for free whenever an intermediate is
reused.

| GLSL | Block identifier | Inputs |
|---|---|---|
| `abs(a)` | `abs<real_field>` | `Operand` |
| `a - b` | `subtract<real_field,real_field>` | `Operand A`, `Operand B` |
| `max(a, b)` | `max<real_field,real_field>` | `Operand A`, `Operand B` |
| `vec2(a, b)` | `vector_field_2d_from_components<real_field,real_field>[5.31.0]` | `X`, `Y` |
| `length(v)` | `length` *property* of the vector field | — |

There is no `sign` block. For scalar *fields*, `compare<real_field,real_field>` with
`Operand B` = the `Zero` constant gives `sign(s)` (checked against the GLSL, 6.2.0-rc).

**Trig blocks read the operand's angle unit** (6.5.3). `sin`/`cos` of a unitless field
take radians (`sin` of 0.5 reads 0.4794), and of a `deg` field take degrees (30 deg
reads 0.5). For `sin(pi u / 2)` on a unitless ratio `u`, multiply `u` by a 90 deg
constant first. `atan<real>` returns degrees with `deg` units (`atan(1)` reads 45 deg),
so don't multiply by 180/pi. `atan2` carries the angle dimension: divide by a `1 rad`
variable before mixing it with lengths.

## The expression block

`evaluate_imp_expression<text,real,dictionary<text,real_field>>[5.30.0]` builds a field
from formula text live, with no recipe import. It's an alternative to importing `p`
(above) when the math is compact. Inputs:
- **`Expression`:** text with the built-ins `x`, `y`, `z` and the dictionary's keys.
- **`Dimensionality`:** the result's unit, set with units, for example
  `set_block_input(e, 'Dimensionality', 1.0, 'mm')`.
- **`Variables`:** a `core.dictionary<list<text>,list<real_field>>` fed by a
  `core.list<text>` of names and a `core.list<real_field>` of values.

Every failure below leaves the block, and everything downstream, `e_DIRTY` with no
error. Checked on 6.5.3 unless marked:
- **No `Variables` dictionary connected:** nothing builds, even `x*x`. Connect one
  with at least one entry (a `D` = 1 mm length is handy).
- **A bare `0` against a length** (`max(x, 0)`): write `0*D`. Ratios against bare
  numbers are fine.
- **`Pi`:** write the number (`3.141592653589793`).
- **Three-argument `min`/`max`:** nest two-argument calls (`max(x, max(y, z))`).
- **`clamp`:** not accepted; build it from `min` and `max`.
- **Dictionary values of mixed dimensions** (a length with a dimensionless or angle
  value; reported on 6.3.3): make every value dimensionless (divide by a 1 mm
  variable), then multiply units back on afterwards.

Accepted functions, reported on 6.3.3: `+ - * / ^`, `min`, `max`, `abs`, `sqrt`,
`pow`, `exp`, `log`, `sin`, `cos`, `tan`, `atan`, `acos`, `floor`, `sign`, `mod`, and
`select(a<b, then, else)` for branches. `atan2` builds on 6.5.3. Rejected: `round`,
`ceil`, `step`, `mix`, `hypot`, `tanh`, bare comparisons, `?:` and `if()`; use
`floor(v + 0.5)` to round. Check a new expression with a probe, since a rejected one
only shows up as a block that never builds. (`evaluate_expression<text,real>` is
different: it takes one variable slot, named `0`.)

GLSL builds a vector just to take its length (`length(vec2(a, b))`): build the 2D
vector field and connect its `length` property, there's no separate length block.

## Parameters and constants

Scalar parameters (`le`, `r1`, `r2`) are `core.var<real>` variables with units set
on creation, connected into the `real_field` operands.

**Connect a real's `scalar field` property, not the real itself.** Every `real`
(a literal variable or a computed block such as `multiply<real,real>`) has a
`scalar field` property, and that connects into any `real_field` operand in any order
(6.5.3). Connecting the real's own output is refused until another operand of the
block already holds a field, for lengths and dimensionless values alike:
`Block "<id>" only fits parameter "Operand A" of block "<id>" if that block is switched
to the "subtract<real,real>" overload, which this call does not do.` (6.3.3 to 6.5.3).
That reads as "wrong type", but the fix is the property, or wiring the field operand first.
A `core.var<real_field>` with the real connected into its `Input` also works. If every
operand is a plain real, use the `<real,real>` overload the error names.

**Literal constants go straight in on 6.6+.** `set_block_input(m, 'Operand B', 0, 'mm')`
sets a field operand to a constant, even with no field operand wired yet (6.6.1-rc).
Pass `units=` for a length. Before 6.6 a `real_field` input refused any value, so for
`max(x, 0.0)` you added a `core.var<real>` named `Zero` at `0` mm and connected it. See
`ntop-notebook-api`'s [blocks and wiring](../../ntop-notebook-api/references/blocks-and-wiring.md).

## Field to body: the `body` property

The final `real_field` becomes an implicit body through its own **`body` property** —
not a conversion block. Nothing turns up for this in `list_available_blocks()`
(`implicit_body`, `implicit_from`, `from_field`, `implicit<real_field` all miss), and
the docs list it only on the Scalar Field type page.

```python
lb = notebook.add_block('core.var<implicit>')
notebook.connect_block_property('Link Field', 'body', lb['id'], 'Input')
notebook.rename_variable(lb['id'], 'Chain Link')
```

## Drafting a cast or molded part

There are no faces to tilt. Offset the untrimmed body by a field that grows with
distance from the neutral plane, `tan(angle) × (z_neutral − |z|)`, built from math blocks
off the draft-angle variable, then trim. One offset tilts every side face at once. It
changes the gradient length by about 1/cos of the draft angle, so check the gradient (see
SKILL.md's "Verifying geometry") before any later shell.

## Verify against the source formula

Build-state `e_OK` says the graph evaluates, not that it's the right function. Put a
plain-Python copy of the formula in the same console script and compare it to
`evaluate_field<real_field,point>` (inputs `Scalar field`, `Point`; wrap it in a
variable to read the value via `get_block_input(var, 'Input')`) at points that
exercise every branch:

- a point on the surface (expect 0) and one inside, one outside;
- each side of every `abs` / `max` / `min` kink (e.g. both inside and beyond the
  `le` straight segment of a link).

For more than a handful of points (a grid or sweep), use `ntop-notebook-api`'s
`batch_probe.py` instead of one probe per point (see its batch-probing reference;
temporary workaround). Agreement to ~1e-4 at all of them confirms the port. Delete the probe variable
afterward. The final body accepts the same probe directly (an implicit connects into
the `Scalar field` input).

Intermediates should already be hidden as they were added, before they built (see
`ntop-notebook-api`'s "Visibility defaults"). As a final check, hide everything but
the final body; every variable defaults to visible, and intermediate fields draw on
top of it:

```python
[notebook.set_block_visibility(b['id'], b['id'] == 'Chain Link')
 for s in notebook.list_sections() for b in notebook.list_blocks(s['id'])
 if b.get('funcId') != 'floating_comment']
```

## Porting a unitless 2D SDF and extruding it

Observed on 6.2.0-rc porting Inigo Quilez's `sdCoolS` (a 2D SDF with no units).

- **Pick a scale** (e.g. 1 GLSL unit = 100 mm) and make every constant a
  `core.var<real>` with length units (`0.2` → `20 mm`). Dimensionless constants
  (`0.5`, `2`, `-1`, `0.4`) can stay unitless. Connect each through its
  `scalar field` property (see "Parameters and constants"), or after the block's
  field operand is wired. On 6.6+ a one-off constant can instead be set straight
  into the operand with `units=`; keep variables for values you'll tune.
- **`round(x/k)` as a count:** `round<real_field,real_field>` takes `Value` and
  `Interval`, so it's `divide(round(x, k), k)` — a dimensionless field you can `min`
  against a plain constant, then `multiply` by the scale length if the GLSL mixes it
  back into a coordinate.
- **`c ? a : b`** is `less_than<real_field,real_field>` (gives a `bool_field`) into
  `core.if<bool_field,real_field,real_field>` (`Condition`, `Then`, `Else`).
- **`sqrt(min(dot2(a), dot2(b)))`** equals `min(a.length, b.length)`: build each
  `vector_field_2d` and use its `length` property, no `sqrt`/`dot` blocks.
- **Extruding the 2D field:** `plane_from_normal<point,vector>[1.1.0]` has a `body`
  property (a half-space). Make two planes at z = ±t/2 with outward normals, wrap
  each `body` in a `core.var<implicit>`, and `boolean_intersect` them with the
  profile's `body` (Blend Type Sharp, see the radius-0 gotcha in the SKILL; Bodies list per
  [blocks and wiring](../../ntop-notebook-api/references/blocks-and-wiring.md#lists)).
  Probing confirmed the slab: −1 mm at z = ±(t/2 − 1), +1 mm at ±(t/2 + 1).
- **Finite bounds:** a field-derived body has infinite bounds. Feed
  `box<point,real,real,real>`'s `bounding box` property (inputs `Center Point`,
  `Length`, `Width`, `Height`) into `set_bounding_box<implicit,bounding_box>`
  (`Body`, `Bounding Box`). Size it from the profile extent, with the slab
  thickness for the extrusion axis.
