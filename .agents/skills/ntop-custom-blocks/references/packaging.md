# Custom-block recipe packaging

How a custom-block definition actually becomes an importable, addressable
block in another notebook, through `import_recipe()`. Everything here is
build-43139-specific; recheck if you're on a different build.

## There is no `import_custom_block()` call

(From 6.3.3 on, `notebook.embed_custom_block(path)` imports a saved `.ntop` directly; see
SKILL.md. Everything below is the recipe-carrier route, needed on builds without it.)

The Notebook API has no dedicated method for this. `notebook.import_recipe()`
is a generic recipe importer, and what makes a recipe register a *custom
block* rather than merge its contents into the consumer is entirely in the
JSON shape — the `imports` / `cbRefs` fields described below. This is a
narrowly scoped recipe workaround for a missing API operation, not a
documented feature.

## The three shapes, in increasing correctness

Given a source notebook with its output marked (`set_block_as_output()`),
exported with `export_as_recipe()`:

**1. Import the bare source recipe directly.** `notebook.import_recipe()` on
the source export as-is merges its `body` into the consumer's own top level.
The consumer ends up with the source's blocks sitting in its graph, not a
custom-block instance. This is indistinguishable from authoring the same
blocks by hand — there is no boundary, no single addable identifier, nothing
in `list_custom_blocks()`.

**2. Wrap it in an otherwise-empty carrier (standalone, verified).** Build a
recipe with the consumer's own name/displayname/description/namespaces/version,
an empty `body`/`inputs`, and the source recipe sitting under `imports: [source]`,
`cbRefs: [0]`:

```json
{
  "name": "<consumer's own name>",
  "displayname": "<consumer's own displayname>",
  "description": "<consumer's own description>",
  "namespaces": [],
  "version": [1, 0, 0],
  "body": [],
  "inputs": [],
  "imports": [ { "...the full source recipe..." } ],
  "cbRefs": [0]
}
```

Importing *this* registers the source as one custom-block definition,
addressable afterward through `list_custom_blocks()`. `cbRefs` is a list of
zero-based indices into `imports` — it's what tells `import_recipe()` "this
entry is a registrable definition," not merge-in content. Verified live: a
standalone "Double Length" (real in, real out) imported this way, instanced
twice, built `e_OK`, and both instances read back the correct doubled value
after save and reopen.

**3. Dependencies need a flat, carrier-level import list (verified).** If the
source notebook itself placed another custom block while it was built, its
own `export_as_recipe()` already looks like case 2's carrier, nested one
level: the source has its *own* `imports` (the exported dependency definitions and versions) and its *own* `cbRefs` indexing into that local array. The two ways to
handle that nesting, and what actually happens:

- **Flatten it: one carrier-level `imports` array holding every dependency
  followed by the parent, with the parent's `cbRefs` rewritten to index into
  that flat array, and the carrier's own `cbRefs` naming the parent's new
  index.** This is the only shape confirmed to import, build `e_OK`, and
  survive save/reopen. For the verified parent with two calls to dependency version 1.0.5
  and three retained dependency versions:

  ```json
  {
    "...consumer metadata...": "...",
    "body": [], "inputs": [],
    "imports": [
      { "...dependency version 1.0.3...": "..." },
      { "...dependency version 1.0.4...": "..." },
      { "...dependency version 1.0.5...": "..." },
      { "...parent...": "...", "cbRefs": [0, 1, 2] }
    ],
    "cbRefs": [3]
  }
  ```

  These are distinct versions, not duplicate copies per call site. Preserve
  the exported definitions, versions, and reference indices. Deduplication
  and version substitution were not tested.

- **Leave the parent's `cbRefs` out** (as if stripping "unused" dependency
  metadata): `import_recipe()` raises **"Invalid function"** immediately. The
  parent's own body still contains `func` references naming the dependency,
  and without `cbRefs` there's nothing telling the importer those references
  resolve against carrier-level siblings.

- **Keep the nesting — place the parent's complete `imports` array *inside*
  the parent entry itself**, rather than flattening it out to carrier-level
  siblings: `import_recipe()` raises **"Corrupt model."** A carrier entry
  must not itself carry a nested `imports` key; every dependency has to be a
  sibling at the carrier's own top level.

`scripts/custom_block_import.py`'s `flatten_definition()` implements the
remap mechanically (recursing if a dependency itself carries nested
imports — generalized, not itself exercised past one level), and
`validate_carrier()` checks for both failure shapes above before anything is
handed to `import_recipe()`.

## Only the carrier's own `cbRefs` entry becomes addable

After importing the flattened carrier above, `list_custom_blocks()` shows
**one** new entry — the parent ("Two Panel Wing Edges" in the verified case),
not the dependency. The consumer's own body, after placing an instance, calls
the parent's function identifier directly; the dependency never appears as
its own callable entry in that consumer. The dependency's definition exists
in the carrier purely to let the parent's internal body resolve — it isn't a
second registered custom block just because it's sitting in `imports`.

This matches the mechanism's own wording: `cbRefs` are indices into `imports`
that specifically mark which entries are *registrable definitions* in the
importing context. A sibling dependency present in `imports` but absent from
the carrier's own `cbRefs` is resolution support, not a registration.

## Preserve dependency versions and reference scope

The verified wing source contains two calls to Single Panel Wing Edges
version 1.0.5. Its imports retain versions 1.0.3, 1.0.4, and 1.0.5, so an
exact matching definition is present. This is not evidence that mismatched
versions resolve by position or that version tags can be ignored.

For already-flat exports, an imported definition's `cbRefs` address the
shared import table. For generalized nested tables, resolve each local table
first and offset all its references when appending it after another branch.
The helper checks that each custom call's signature and version resolve
through that definition's own `cbRefs`. Deeper and branched shapes have
offline regression coverage only; native acceptance remains unverified.

## Offline validation performed

`scripts/custom_block_import.py`'s `build_import_carrier()` was run against
the actual exported source recipes from both verified live sessions
(a standalone real-in/real-out block, and the two-call, three-version dependency
case) and its output compared field-for-field against the hand-built carrier
JSON that was separately imported live and confirmed to build and persist
correctly. Both reproduced the verified carrier exactly — same `imports`
order, same remapped `cbRefs`, no stray `imports` key on any entry. This
confirms the packaging *logic*; it does not by itself confirm that running
this exact script end-to-end against a live console would succeed, since the
live verification itself used a hand-built carrier assembled before this
generalized script existed. `scripts/test_custom_block_import.py` covers the
same shapes with synthetic, customer-data-free fixtures and also asserts
`validate_carrier()` rejects both known-bad shapes above.
