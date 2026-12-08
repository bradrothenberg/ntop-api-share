# Worked examples

Each example is a port of a notebook that was built and checked in nTop (the originals
are in the Notebook API `ntop-modeling` skill). The steps are written as
`name = block(input = value)` using nTop's block and input names. They describe the
model and aren't code for any particular interface. Each page shows bad, better and
best versions, why each one behaves as it does, and the probe values that tell them
apart.

| Example | Shows |
|---|---|
| [Boolean bulge handling](boolean_bulge_handling.md) | Blended union bulges between coplanar faces. Bad: blend only. Better: trim afterwards (but the trim face coincides). Best: overbuild the inputs, then trim last. |
| [Boolean subtract invisible zeros](boolean_subtract_invisible_zeros.md) | A subtract tool flush with the target's faces leaves hidden zero surfaces that surface under an offset. Better: extend the tool past the faces. Best: an infinite tool (a 2D profile). |
| [Non-SDF example](non_sdf_example.md) | A remapped (stretched) sphere: correct surface, but gradient length 0.5 along the stretch, so offsets and shells are distorted there. |
| [SDF chain link](sdf_chain_link.md) | Inigo Quilez's GLSL `sdLink` ported line by line to field blocks, ending in the field's `body` property, then checked against the formula computed independently. |

The probe values for the two boolean examples are worked out from the math. The non-SDF
and chain-link values match readings from the original notebooks.
