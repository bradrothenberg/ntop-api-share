# Boolean bulge handling

> **Notation:** each step is written as `name = block(input = value)` using nTop's block and
> input names. It describes the model; it isn't code for any particular interface.
> Ported from a notebook that was built and checked in nTop.

**Problem:** a blended union of two bodies whose faces are coplanar "bulges" out past
those faces. **Fix:** overbuild the inputs past the final faces, union them, then trim
back to the final faces as the last step.

```text
origin = pt(0, 0, 0)
blend  = 5 mm

# Two boxes forming a cross in XZ, both 10 mm thick in Y.
# Their front and back faces (y = ±5 mm) are coplanar.
a1 = box(center_point = origin, length = 30 mm, width = 10 mm, height = 10 mm)
b1 = box(center_point = origin, length = 10 mm, width = 10 mm, height = 30 mm)

# BAD: blended only. The rounded blend bulges out of the coplanar front and back
# faces, all the way around the joint.
bad = boolean_union(blend_type = ROUNDED, blend_radius = blend, bodies = [a1, b1])

# Infinite trimming tool for the front and back faces: a 10 mm slab about y = 0.
plane = plane_from_normal(origin = origin, normal = vec(0, 1, 0))
slab  = thicken_implicit(body = plane, thickness = 10 mm)

# BETTER: trims the bulges back to the intended faces. But the trim faces coincide
# with the boxes' own faces at y = ±5 mm, and that coincident trim can distort the
# field (it shows up under a later offset).
better = boolean_intersect(blend_type = SHARP, blend_radius = 0 mm,
           bodies = [boolean_union(blend_type = ROUNDED, blend_radius = blend, bodies = [a1, b1]),
                     slab])

# BEST: overbuild the inputs (100 mm in Y instead of 10), blend, then trim last with
# the same slab. The trim alone defines the front and back faces, so no faces coincide.
a2 = box(center_point = origin, length = 30 mm, width = 100 mm, height = 10 mm)
b2 = box(center_point = origin, length = 10 mm, width = 100 mm, height = 30 mm)
best = boolean_intersect(blend_type = SHARP, blend_radius = 0 mm,
         bodies = [boolean_union(blend_type = ROUNDED, blend_radius = blend, bodies = [a2, b2]),
                   slab])
```

## Check

Probe just outside the front face, near the blend:
`evaluate_field(scalar_field = body, point = pt(6 mm, 5.5 mm, 6 mm))`.

| Body | Expected value (worked out from the math) |
|---|---|
| `bad` | about −0.5 mm: bulge material outside the intended face (assuming a circular rounded blend) |
| `better` | about +0.5 mm |
| `best` | about +0.5 mm |
