# Building geometry from field math

How to turn a signed-distance function written as code (a GLSL/Shadertoy `sdXxx`, a
paper's formula) into scalar and vector field blocks that end in an implicit body. The
worked port of Inigo Quilez's `sdLink` is the
[SDF chain link example](../examples/sdf_chain_link.md).

Code here is illustrative pseudocode using nTop block and input names. It isn't tied to
any interface.

## Start from a position field

Everything hangs off a vector field of the coordinates, built with Vector Field from
Components (inputs X, Y, Z). The components are the coordinate fields `x`, `y`, `z` in
length units (shown here as `X`, `Y`, `Z`):

```text
p = vector_field_from_components(x = X, y = Y, z = Z)
```

Its properties do the swizzling, so you don't need extra blocks:

| GLSL | `p` property | Type |
|---|---|---|
| `p.x`, `p.y`, `p.z` | `.x`, `.y`, `.z` | Scalar Field |
| `p.xy`, `p.yz`, `p.zx` | `.xy`, `.yz`, `.zx` | 2D Vector Field |
| `length(p)` | `.length` | Scalar Field |

A 2D vector field has `.length`, `.x` and `.y` the same way, and properties chain
(`p.zx.length` for `length(p.xz)`).

## Line-by-line mapping

Translate one GLSL expression per step, and name each intermediate after what the
source calls it (`q_y`, `d_xy`). The port then reads like the source, which makes it
easy to check.

| GLSL | Block | Inputs |
|---|---|---|
| `abs(a)` | Abs | Operand |
| `a - b` | Subtract | Operand A, Operand B |
| `max(a, b)` | Max | Operand A, Operand B |
| `vec2(a, b)` | 2D Vector Field | X, Y |
| `length(v)` | `.length` *property* of the vector field | — |
| `sign(s)` | Compare | Operand A = s, Operand B = 0 |
| `c ? a : b` | Less Than (gives a bool field) → If | Condition, Then, Else |
| `round(x / k)` | Divide(Round(Value = x, Interval = k), k) | Round takes Value and Interval |

There is no Sign block; Compare against zero gives the same result for scalar fields.

A GLSL vector built only to take its length (`length(vec2(a, b))`) becomes the 2D vector
field's `.length` property. There's no separate length block.

`sqrt(min(dot2(a), dot2(b)))` equals `min(a.length, b.length)`, so you don't need
`sqrt` or `dot` blocks.

## Parameters, constants and units

- Make scalar parameters (`le`, `r1`, `r2`) values with length units, and feed them
  into field operands as fields: connect the value's `scalar field` property. A plain
  scalar can be refused until another operand already holds a field (6.3.3 to 6.5.3).
- **Constants are real operands.** The `0.0` in `max(x, 0.0)` is a term in the formula.
  It needs length units to combine with a length field. Don't drop it.
- **Dimensionless vs. length.** A unitless value (`sin` of an angle, a ratio) may not
  combine with a length-valued field in the same operation. Look for a field-typed
  version of the block or an explicit conversion. Don't strip units off the length side
  to make it fit.
- **Porting a unitless 2D SDF:** pick a scale (e.g. 1 GLSL unit = 100 mm) and give
  every length constant units (`0.2` → `20 mm`). Dimensionless constants (`0.5`, `2`,
  `-1`) stay unitless.

## Field to body: the `body` property

The final scalar field becomes an implicit body through its own **`body` property**, not
a conversion block: `chain_link = link_field.body`.

## Extruding a 2D field

A 2D field is infinite along the third axis. To give it thickness `t`, intersect it with
two half-spaces at z = ±t/2. A Plane from Normal (Origin, Normal) has a `body` property
that is a half-space:

```text
top    = plane_from_normal(origin = pt(0, 0,  t/2), normal = vec(0, 0,  1)).body
bottom = plane_from_normal(origin = pt(0, 0, -t/2), normal = vec(0, 0, -1)).body
slab   = boolean_intersect(blend_type = SHARP, blend_radius = 0 mm,
                           bodies = [profile_field.body, top, bottom])
```

Check the half-space's sign with a probe: just inside the slab should be negative
(−1 mm at z = ±(t/2 − 1 mm)) and just outside positive. If one plane reads the wrong
way, flip its normal.

**Finite bounds:** a field-derived body has infinite bounds. Pass a box's `bounding_box`
property (Box: Center point, Length, Width, Height) into `set_bounding_box(body,
bounding_box)`. Size it from the profile extent, using the slab thickness for the
extrusion axis.

## Verify against the source formula

A field that evaluates without error isn't necessarily the right function. Compute the
source formula independently, outside nTop, and compare it with Evaluate Field at points
that exercise every branch:

- a point on the surface (expect 0), one inside, one outside;
- each side of every `abs` / `max` / `min` / `?:` kink, such as both inside and beyond
  the `le` straight segment of a link.

Agreement to about 1e-4 (in the formula's length units) at all of them confirms the
port. For a grid or sweep, use Evaluate Field's point-list version. The final body accepts the same probe, since an implicit body is a scalar field.
