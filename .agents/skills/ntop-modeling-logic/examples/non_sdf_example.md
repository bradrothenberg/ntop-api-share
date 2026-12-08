# Non-SDF example: a stretched sphere

> **Notation:** each step is written as `name = block(input = value)` using nTop's block and
> input names. It describes the model; it isn't code for any particular interface.
> Ported from a notebook that was built and checked in nTop.

**Problem:** a sphere stretched by remapping its coordinates is a valid implicit (the
surface is a correct ellipsoid), but its field is no longer a distance field. Offsets
and shells are scaled by the gradient length, so they come out wrong wherever that
length isn't 1.

```text
x_scale = 0.5          # dimensionless
radius  = 5 mm

sphere_body = sphere(center_point = pt(0, 0, 0), radius = radius)

# Evaluate the sphere at (0.5 x, y, z): stretches it 2x along X (semi-axis 10 mm).
final = remap_field(scalar_field = sphere_body,
                    x = multiply(operand_a = X, operand_b = x_scale),
                    y = Y,
                    z = Z)

# Both probe points are on the surface.
eval_pt_1 = pt(0, radius, 0)              # on the unstretched axis
eval_pt_2 = pt(radius / x_scale, 0, 0)    # on the stretched axis, (10 mm, 0, 0)

g1 = evaluate_field_gradient(scalar_field = final, point = eval_pt_1)
g2 = evaluate_field_gradient(scalar_field = final, point = eval_pt_2)
```

## Check

| Probe | Expected gradient length | Meaning |
|---|---|---|
| `g1.length` | 1.0 | Unit gradient here, so shells and offsets behave. |
| `g2.length` | 0.5 | A 1 mm offset moves this surface 2 mm. Shells and offsets are distorted along X. |

These match the original notebook's readings.
