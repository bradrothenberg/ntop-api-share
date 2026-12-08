# Field-based analysis: undercut rays and mold halves

> **Notation:** each step is written as `name = block(input = value)` using nTop's block and
> input names. It describes the model; it isn't code for any particular interface.
> Unlike the other examples, this one hasn't been built in a notebook yet. The expected
> values were computed independently from exact box distance fields.

**Problem:** check a part for casting or molding without meshing it: which faces have
too little draft, which are undercuts, and how the sand or tool splits into two halves.
**Approach:** read everything off the part's own field.

```text
# A C-shaped part in XZ, 20 mm deep in Y (y = -10 .. 10 mm). Pull direction: Z.
base     = box from x 0..20, z 0..5
post     = box from x 15..20, z 5..25
overhang = box from x 0..20, z 20..25
part = boolean_union(blend_type = SHARP, blend_radius = 0 mm, bodies = [base, post, overhang])
```

The pocket between the base and the overhang opens only sideways (toward −X), so a
straight pull in Z can't clear it.

## 1. Draft from the gradient

At a surface point `s`, the outward normal is the normalized gradient:
`n = evaluate_field_gradient(scalar_field = part, point = s)`, divided by its length. The
draft angle against the pull `d = (0, 0, 1)` is `asin(|n · d|)`. Faces below the
minimum draft (say 0.5°) are flagged and not traced, because a ray along a face that is
parallel to the pull never leaves it.

## 2. Pull-direction rays

For each surface point with enough draft:

```text
p = s + 0.15 mm × n                     # start just off the face
dir = sign(n · d) × d                   # toward the mold half the face looks at
loop:
    f = evaluate_field(scalar_field = part, point = p)
    if f < 0: undercut                  # hit material
    p = p + dir × max(f, 0.2 mm)        # f is an empty sphere's radius: safe step
    if p is outside the part's box (+1 mm): escaped
```

This loop runs outside the block graph, as repeated Evaluate Field calls (a point-list
version evaluates many rays per step). The minimum step keeps a ray from crawling where
the field is tiny along a nearly vertical wall. It must stay smaller than the thinnest
wall the ray could otherwise step over.

| Start point (mm) | Face | Expected result |
|---|---|---|
| (5, 0, 20) | underside of the overhang, normal −Z | **undercut:** runs down through the pocket and hits the base, at z ≈ 4.8 after 9 field reads |
| (5, 0, 0) | underside of the base, normal −Z | escapes downward after 3 reads |
| (5, 0, 25) | top of the overhang, normal +Z | escapes upward after 3 reads |
| (15, 0, 12) | inner face of the post, normal −X | not traced: draft 0° |

## 3. Material above and below

The union of copies of the part shifted down along Z is negative wherever material lies
somewhere above a point. Shifting up gives "material below".

```text
step = 1 mm
n    = 30                               # n × step must cover the part's height
above = boolean_union(blend_type = SHARP, blend_radius = 0 mm, bodies = [
          remap_field(scalar_field = part, x = X, y = Y, z = add(Z, k × step)) for k = 1..n ])
below = boolean_union(blend_type = SHARP, blend_radius = 0 mm, bodies = [
          remap_field(scalar_field = part, x = X, y = Y, z = subtract(Z, k × step)) for k = 1..n ])
```

Sand or tool material with part above it can only drop away (the lower half); with part
below it, it can only lift (the upper half). Where both are negative, the material is
trapped, and that region needs a core or a side action.

| Probe (mm) | `above` | `below` | Meaning |
|---|---|---|---|
| (5, 0, 10.5), in the pocket | −2.5 | −2.5 | trapped: part above and below, needs a core |
| (5, 0, −3.5), under the base | −2.5 | 4.5 | lower half, drops |
| (10, 0, 30.5), over the top | 6.5 | −2.5 | upper half, lifts |
| (−5, 0, 10.5), beside the part | 5.0 | 5.0 | neither: free, goes with either half |

Keep `above` and `below` as two fields and classify from both. Folding them into one
classification field with min and max (using `−above` and `−below`) can leave sheets
that are exactly 0 without crossing; if you do fold them, classify with an explicit rule
for 0 and keep sample points off round coordinates. See "Watch for zeros that don't
cross" in [SKILL.md](../SKILL.md).

## Check

- The ray table above, read with Evaluate Field and Evaluate Field Gradient at the listed
  start points.
- The four `above` / `below` probes, which also confirm the sign of the shifts: if
  "under the base" reads negative for `below`, the shift direction is flipped.
- A swept check of the halves: every sample on the lower half's surface, moved 0.3 mm
  into that half, should read `below > 0`, and every one on the upper half `above > 0`.
  Any that don't are points where the half can't be drawn.
