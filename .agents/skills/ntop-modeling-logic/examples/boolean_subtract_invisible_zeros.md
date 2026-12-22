# Boolean subtract: invisible zeros

> **Notation:** each step is written as `name = block(input = value)` using nTop's block and
> input names. It describes the model; it isn't code for any particular interface.
> Ported from a notebook that was built and checked in nTop.

**Problem:** a subtract tool whose end faces coincide with the target's faces leaves
"invisible" zero surfaces inside the result. They don't show at the surface, but a later
offset grows them. **Fix:** extend the tool well past the target, or use an infinite
tool.

```text
# Target: a 10 mm radius disc, z = 0 .. 10 mm.
target = cylinder(point_1 = pt(0, 0, 0), point_2 = pt(0, 0, 10 mm), radius = 10 mm)

# BAD: the naive CAD-style through-hole, exactly as tall as the target. Its end faces
# coincide with the target's top and bottom faces.
tool_bad = cylinder(point_1 = pt(0, 0, 0), point_2 = pt(0, 0, 10 mm), radius = 5 mm)

# BETTER: the tool runs 10 mm past both faces (z = -10 .. 20 mm), so the field
# increases steadily near the faces you care about. The overlap must be at least as
# large as any offset you'll apply downstream.
tool_better = cylinder(point_1 = pt(0, 0, -10 mm), point_2 = pt(0, 0, 20 mm), radius = 5 mm)

# BEST: an infinite tool, a 2D circle profile (normal +Z) used directly as a body.
# It has no end faces at all. Only valid if the infinite tool can't hit any other
# part of the geometry.
tool_best = circle(center_point = pt(0, 0, 0), radius = 5 mm, normal = vec(0, 0, 1))

drill(tool) = boolean_subtract(blend_type = SHARP, blend_radius = 0 mm,
                               primary_body = target, subtraction_bodies = [tool])

result_bad    = drill(tool_bad)
result_better = drill(tool_better)
result_best   = drill(tool_best)
```

## Check

Offset each result outward by 1 mm (`offset_body(body = result, distance = 1 mm)`) and
probe on the hole axis just above the top face, at `pt(0, 0, 10.5 mm)`. The hole should
stay open, so the value should be positive.

| Result | Expected value (worked out from the math) |
|---|---|
| `result_bad` | about −0.5 mm: the hidden zero surface at the old tool end grows a cap across the hole |
| `result_better` | about +4 mm |
| `result_best` | about +4 mm |
