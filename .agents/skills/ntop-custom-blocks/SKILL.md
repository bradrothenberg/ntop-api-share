---
name: ntop-custom-blocks
description: Create, import, inspect and update nTop custom blocks through the Notebook API: mark a notebook's inputs and output, import it into another notebook (including nested custom-block dependencies), read an existing custom block's identifier/version/input order/types/defaults before wiring, and handle interface changes without duplicating or corrupting a definition. Use for "package this as a custom block", "import this part", "the source part changed, update the consumers", or any `move_block_to_input`/`set_block_as_output` task. Requires `ntop-notebook-api`.
metadata:
  release: external
  audience: public
---

# Creating, importing, and maintaining nTop custom blocks

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

Mechanics for the Notebook API's custom-block boundary: marking a notebook's
inputs and output, packaging it as an importable definition, inspecting what
was actually imported, and keeping consumers in sync when a source changes.
The recipe route below was verified against Notebook API build 43139 (6.2.0-rc);
`embed_custom_block` is reported working on 6.3.3 and 6.4.2. Recheck build-specific
claims if you're on a different build.

This is the layer `ntop-assembly-modeling` explicitly left open ("How a
marked notebook actually becomes an importable custom block in another
notebook is a separate, file-level step this skill hasn't verified against
the live console API"). That gap is closed here. Use `ntop-assembly-modeling`
for *when* to draw a part boundary, share an evaluation, or resize a fixed
feature; use this skill for the actual API calls and recipe shape that make a
part notebook into a custom block somewhere else. Geometry verification
(does the built shape match a reference) is out of scope here — that's
`ntop-modeling` and, for CAD-sourced parts, `ntop-cad-reconstruction`. This
skill only covers registration, wiring, build state, and save/reopen
persistence.

## Mark a notebook's inputs and output

All three calls are from `ntop-notebook-api`'s
[blocks and wiring](../ntop-notebook-api/references/blocks-and-wiring.md)
reference (build 43079+) — this is just the order that actually works for a
custom-block source:

1. Build the construction normally.
2. **Rename each block before promoting it** with
   `notebook.move_block_to_input(block_id)`. Promotion frees the block's
   auto-generated name for reuse, and a later `add_block()` elsewhere in the
   same notebook can collide with that freed name silently — naming first is
   the only way to dodge it, not a style preference.
3. `notebook.move_block_to_input(block_id)` for each input. Inputs must be
   literals or unwired placeholders: a variable whose `Input` is wired from
   another block is refused with no reason given. Build the computation
   downstream of the inputs. Once promoted, an input no longer answers to
   `rename_variable()`, `delete_variable()` or `block_state()` (see blocks and
   wiring for the round trip through `move_block_to_body()`).
4. `notebook.set_block_as_output(block_id)` for the one output. Refuses
   outright if the notebook already has an output; auto-demotes a block that
   was itself an input.
5. Save the source notebook, then `notebook.export_as_recipe(path)` it. This
   exported recipe is the artifact everything below imports. For `embed_custom_block`,
   check the output reads `e_OK` before saving: an output saved unbuilt fails with "Not a
   valid custom block; output may be absent or missing inputs". A hidden field output with
   nothing downstream has been reported staying unbuilt (6.5.0); if so, show it until it
   builds, an exception to the hide-everything default. If you edit its JSON,
   literals are SI base units (a length of 20 is 20 m); see
   [recipe literals](../ntop-notebook-api/references/verification-and-recipe-import.md#recipe-import-fallback-only).

A marked source is a normal notebook you can still open and build on its
own — marking doesn't change how it evaluates, only what a later import sees
as its boundary.

## Import it elsewhere

**Try `embed_custom_block` first.** `notebook.embed_custom_block(path)`
takes a saved `.ntop` (with its inputs/output marked) and registers it as a custom
block in one call, with no carrier recipe. A source that itself embeds custom blocks
works too (reported two levels deep, through save and reopen), and only the source
appears in `list_custom_blocks()`. Embedding the same file again after editing it
replaces the copy and keeps placed instances' wiring. Afterwards:

```python
notebook.list_custom_blocks()            # new entry; see the name note below
inst = notebook.add_block(entry_id)      # id looks like user_func_<uuid><real,real>
notebook.list_block_inputs(inst)         # the marked inputs
```

The entry's name is the source notebook's display name, not its file name: a display
name inherited from a recipe import survives `save_notebook_as`, so two entries can
share a name, and the `id` may have no `[version]`. Find the new entry by the uuid in
its `id` (diff `list_custom_blocks()` before and after) or by its input signature.

Related calls on the same build: `open_custom_block(name)`,
`current_open_custom_block()` and `close_current_open_custom_block()` (enter,
check and leave a definition's internals). Confirm they exist in
`dir(notebook)` on your build; if `embed_custom_block` is missing (older builds),
use the recipe route below. Still run the "Verify" checks afterwards.

**External references** (GUI only). The app setting "Import blocks as external
references" (General) links a custom block instead of embedding a snapshot; the console
has no call for it. On reopen the definition refreshes, but placed instances keep their
old input values while new instances take the new defaults, so re-check instance inputs
after a source change (reported on 6.3.3).

**Recipe route (fallback).** There is no `import_custom_block()` method. What makes
an import register a custom-block *definition*, instead of merging the source's
blocks into the consumer's own graph, is entirely in the recipe JSON shape fed to
`notebook.import_recipe()`. [packaging.md](references/packaging.md) has the
full mechanics, including the two ways to get this wrong and the exact errors
they produce (`"Invalid function"`, `"Corrupt model"`). The short version:

- **No dependencies (standalone):** wrap the exported source in an otherwise
  empty carrier recipe — the consumer's own name/displayname/description/
  namespaces/version, empty `body`/`inputs`, `imports: [source]`,
  `cbRefs: [0]`. Import that carrier.
- **The source itself placed another custom block (dependency-nested):** its
  export already has a nested `imports`/`cbRefs` pair one level down. Flatten
  that into one carrier-level `imports` array — every dependency as a
  sibling, the source last — with the source's `cbRefs` remapped to the new
  flat indices and the carrier's own `cbRefs` naming the source's new index.
  Don't leave the nesting in place, and don't strip the source's `cbRefs` to
  "clean up" the dependency references — both produce specific, named
  failures (see packaging.md).

`scripts/custom_block_import.py` does this for you —
`import_custom_block(notebook, source_path, work_dir)` handles both cases
(a dependency-free source is just the degenerate case of the same flattening
logic) and raises before calling `import_recipe()` if the carrier it built
has either known-bad shape. Run it inside the console:

```python
exec(open(r'<path-to-skill>/scripts/custom_block_import.py').read())
imported = import_custom_block(notebook, r'C:\path\to\source-export.json', r'C:\scratch\work_dir')
```

Then `notebook.add_block(imported['id'])` to place an instance, and use the
**instance id `add_block()` returns** — not the signature string — for
`list_block_inputs()` and every setter afterward (see
[interfaces.md](references/interfaces.md) for why that distinction matters
and bites specifically on custom blocks).

## Inspect before you wire

Don't assume a custom block's input order, types, dimensions, or defaults
from the source notebook's own author, a doc comment, or memory of building
it. [interfaces.md](references/interfaces.md) covers the actual inspection
path (`list_custom_blocks()` → `add_block()` → `list_block_inputs()` on the
*instance* id) and an interface-contract table worth recording once you've
measured it, adapted from an older CLI-era contract table with the parts that
build 43139 has since superseded called out explicitly.

## When the source changes

An imported definition is a snapshot — editing the source notebook later
does not retroactively update anything that already imported it (with
`embed_custom_block`, embedding the edited file again replaces it in place; the
workflow below is for the recipe route and for interface changes), and there's
no verified way to detect "my import is stale" except re-checking against the
current source export. [interfaces.md](references/interfaces.md) has the
re-import/replace/rewire workflow and the manifest discipline for tracking it
across more than a couple of consumers, which is the mechanics-level version
of what `ntop-assembly-modeling` already asks for at the part-boundary level.

**No deletion call was verified for a stale custom-block *definition*.**
`delete_block()` / `delete_variable()` remove instances; nothing in this
build was found to clear an unused entry out of `list_custom_blocks()`. Leave
it registered, or use the native custom-block UI — don't invent an API method
that isn't in `dir(notebook)`.

## Verify, excluding geometry

After an import, confirm four things — not that the geometry looks right,
which belongs to `ntop-modeling`/`ntop-cad-reconstruction`:

1. **Registration** — the new entry actually appears in
   `notebook.list_custom_blocks()`: diff the list before and after and match the new
   uuid, since names can repeat (the `custom_block_import.py` helper checks this itself).
2. **Wiring** — each placed instance's inputs actually took, via
   `get_block_input_meta()` (`ntop-notebook-api`'s fan-out/wiring checks apply
   unchanged to a custom-block instance's inputs).
3. **Build state** — `notebook.block_state(instance_id)['buildState'] ==
   'e_OK'` for each placed instance, not just "no exception was raised" on
   the setters.
4. **Save/reopen persistence** — save the consumer, reopen it, and re-read
   the same instances' input values and build state. This is the check that
   actually distinguishes "the import looks right in this session" from "the
   import is really there" — both the standalone and dependency-nested cases
   were verified this way, not just immediately after import.

## What's verified here vs. generalized

Live-verified on build 43139: a standalone real-in/real-out definition
imported and instanced twice, and a two-level dependency case (one parent
with two calls to dependency version 1.0.5 and three retained versions) imported, instanced, edited,
and reopened with `e_OK`. Both are geometry-unverified by design — only
registration, wiring, build state, and persistence were checked.

Generalized but not itself run live: dependency chains deeper than two
levels (a dependency that itself imports a dependency) — the packaging logic
in `custom_block_import.py` recurses to handle this, and
[packaging.md](references/packaging.md) says so explicitly where it applies.
Treat that path as a reasoned extension of the verified two-level case, not
as independently confirmed.

Process launch, PID verification, and console transport (the SSH console,
`ntc.ps1`, the one-statement-per-send rule) are `ntop-notebook-api`'s
territory — nothing here duplicates them. Get a console the way that skill
describes, then come back here once `notebook` is bound.
