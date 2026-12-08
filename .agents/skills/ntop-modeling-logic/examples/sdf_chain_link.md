# SDF chain link: porting GLSL to field blocks

> **Notation:** each step is written as `name = block(input = value)` using nTop's block and
> input names. It describes the model; it isn't code for any particular interface.
> Ported from a notebook that was built and checked in nTop.

A line-by-line port of Inigo Quilez's `sdLink`
([iquilezles.org/articles/distfunctions](https://iquilezles.org/articles/distfunctions)):

```glsl
float sdLink(vec3 p, float le, float r1, float r2) {
    vec3 q = vec3(p.x, max(abs(p.y) - le, 0.0), p.z);
    return length(vec2(length(q.xy) - r1, q.z)) - r2;
}
```

Each value is named after the GLSL expression it computes. The link runs along Y and
lies in the XY plane.

```text
le = 10 mm      # half-length of the straight segment along Y
r1 = 8 mm       # centerline radius of the rounded ends
r2 = 2.5 mm     # wire (tube) radius

# Position field. Swizzles come from its properties: .x/.y/.z, .xy, .length.
p = vector_field_from_components(x = X, y = Y, z = Z)

# max(abs(p.y) - le, 0): clamps |y| over the straight segment, stretching a torus.
# The 0 is a real operand: give it length units.
q_y = max(operand_a = subtract(operand_a = abs(operand = p.y), operand_b = le),
          operand_b = 0 mm)

# vec2(p.x, q.y): its .length is length(q.xy).
q_xy = vector_field_2d(x = p.x, y = q_y)     # 2D Vector Field block

# length(q.xy) - r1: signed distance to the centerline, in the link's plane.
d_xy = subtract(operand_a = q_xy.length, operand_b = r1)

# length(vec2(d_xy, q.z)) - r2: the finished SDF.
link_field = subtract(operand_a = vector_field_2d(x = d_xy, y = p.z).length, operand_b = r2)

# Field -> implicit body through the field's own body property (no conversion block).
chain_link = link_field.body
```

## Check against the source formula

Compute the formula independently, outside nTop, with lengths in mm:

```text
sd_link(x, y, z):
    qy = max(|y| - 10, 0)
    return hypot(hypot(x, qy) - 8, z) - 2.5
```

Compare `evaluate_field(scalar_field = chain_link, point = pt(x mm, y mm, z mm))`
with `sd_link(x, y, z)` at points that cover every branch. Expect agreement to about
1e-4 at all of them:

| Point (mm) | Why | `sd_link` |
|---|---|---|
| (10.5, 0, 0) | on the surface | 0 |
| (8, 0, 0) | inside, on the centerline | −2.5 |
| (0, 0, 0) | outside, in the hole | 5.5 |
| (8, 5, 0) | inside the straight segment (\|y\| < le) | −2.5 |
| (8, 15, 0) | beyond the straight segment | ≈ −1.066 |
| (−10.5, −12, 0) | negative y, beyond the segment | ≈ 0.189 |
| (8, 0, 2) | off-plane | −0.5 |
