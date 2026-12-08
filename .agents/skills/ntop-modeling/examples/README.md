# Worked examples for ntop-modeling

Each example here is a notebook built and numerically verified through the live
console workflow this skill documents — not a hand-written sample. A `.ntop` file is
a native nTop project file (opaque, binary); it can only be produced by actually
building the thing in nTop and saving, so add examples here only from a real session,
not by writing content directly.

## Layout

- `<slug>.ntop` — the native notebook for one worked example.
- `recipes/<slug>.json` — that notebook's `export_as_recipe(path, recipe_only=False)`
  dump, including any block/floating comments left on it. Recipe JSON is readable and
  diffable where the native file isn't, so point anyone (or any agent) explaining the
  example at the recipe first.

## What's here

- **`boolean_bulge_handling`** — avoiding union "bulges" between near-coincident
  faces; best fix is overbuild-then-trim.
- **`boolean_subtract_invisible_zeros`** — avoiding invisible-zero offsets from
  coincident faces on a boolean subtract; best fix is an infinite tool body.
- **`non_sdf_example`** — a stretched sphere field that's a valid implicit but not an
  exact SDF, and where that breaks shelling/offsets.
- **`sdf_chain_link`** — Inigo Quilez's GLSL `sdLink` ported line by line to scalar
  and vector field blocks, ending in an implicit via the field's `body` property;
  matched the GLSL to ~1e-4 at 7 points. See
  [field modeling](../references/field-modeling.md).

## Adding an example

1. Build and verify the example live, following the loop in
   [../SKILL.md](../SKILL.md).
2. Leave comments on the blocks/variables that need explaining —
   `set_block_comment()` / `add_floating_comment()` — before exporting, so the
   explanation travels with the graph instead of living only in a write-up.
3. Save the native notebook as `<slug>.ntop` here, and
   `export_as_recipe(path, recipe_only=False)` to `recipes/<slug>.json`.
4. If the example is written up anywhere (a reference doc, a PR description), link
   both files from there.

Exporting a recipe does not verify it re-imports cleanly. If round-trip import matters
for a given example, test it in a separate scratch notebook rather than the one being
saved as the example.
