# Inspecting and tracking a custom block's actual interface

## Never guess a custom block's identifier or signature

Same rule as `ntop-notebook-api`'s "Finding blocks," sharpened for custom
blocks specifically, where the cost of guessing wrong is a silent interface
mismatch rather than an obvious lookup failure:

1. **`notebook.list_custom_blocks()`** is the only source of truth for what's
   actually registered in the current notebook, and the identifier it returns
   (`user_func_<uuid><types>[version]`) is what `add_block()` needs — not the
   source notebook's own internal `name` field, not anything assembled from
   the source recipe JSON by hand.
2. **`add_block()` that identifier**, then use the **instance id it returns**
   — not the signature string itself — for every follow-up call.
   `list_block_inputs()` on the bare signature string raises `No block with
   the id "user_func_..." exists in the notebook`, even immediately after
   `add_block()` accepted that exact string. The two calls want different
   kinds of identifier (function signature vs. placed-block instance id);
   this is a confirmed papercut in `ntop-notebook-api`'s block-finding notes,
   not something unique to custom blocks, but it bites hardest here because a
   custom block's signature string is the thing you're most likely to have
   just typed from memory.
3. **`list_block_inputs(instance_id)`** on the real instance id gives the
   actual input order, names, and types — including the trailing
   `isReturnValue: True` entry for the output, which isn't an input (see
   `ntop-notebook-api`'s verification reference for that gotcha generally).
4. **Dimension, units, and default** come from the same input-metadata path
   `ntop-notebook-api` already documents (`get_block_input_meta()`,
   `get_block_input_units()`) — a custom block's own inputs behave like any
   other block's once instanced, nothing custom-block-specific changes here.
   Note the existing caveat that applies to any fresh input: what reads back
   is the *compiled default*, not proof a script explicitly set it.

## Interface contract worth recording

Before wiring an assembly against an imported definition, write down what was
actually measured — not what the source notebook's author intended it to be:

| Field | Where it comes from |
|---|---|
| Identifier (function + version) | `list_custom_blocks()` entry, exact string |
| Input name and position | `list_block_inputs(instance_id)`, in order |
| Input type (scalar vs. field, etc.) | Same call, `type` per entry |
| Dimension / units | `get_block_input_meta()` / `get_block_input_units()` per input |
| Default | Fresh instance's input value before anything is set |
| Output | `list_block_inputs()`'s trailing `isReturnValue` entry's type |
| Source | The exported recipe path this definition came from, and when |

## Handling an interface change

An imported definition is a snapshot, embedded at import time. Editing the
source notebook later does nothing to notebooks that already imported it —
there is no live link (`ntop-assembly-modeling`'s "Keep imports and sources
in sync" states this at the assembly-judgment level; this is the same fact
at the mechanics level).

When a source's input count, input types, or output type actually changes:

1. Re-run the packaging in [packaging.md](packaging.md) against the updated
   source export — this produces a new definition, it does not patch the old
   one in place.
2. Import the new definition into each consumer that needs it.
   `check_preconditions()` in `custom_block_import.py` will refuse a second
   import of a definition whose base name already has a matching
   `list_custom_blocks()` entry — on an interface change that guard is
   correct to override deliberately (it exists to catch *accidental*
   re-imports, not to block a real update), but do it by hand, with the old
   definition's instances already identified, not by relaxing the guard
   generally.
3. For each existing instance built against the old interface:
   `add_block()` the new identifier, wire its inputs to match (position and
   type may both have moved — reconfirm against the new
   `list_block_inputs()`, don't assume the old wiring order still applies),
   then reconnect whatever consumed the old instance's output.
4. Remove the obsolete instances with `delete_block()` once nothing still
   references them.
5. **There is no verified call for removing the obsolete *definition*** —
   `list_custom_blocks()` has no companion delete, and nothing in this build
   was found to clear a stale entry out of that list via the API. Leave it
   registered and unused, or use the native custom-block-management UI if the
   task genuinely needs it gone; don't invent an API method that isn't in
   `dir(notebook)`.
6. Re-verify each updated consumer the same way a fresh import is verified
   (see `../SKILL.md`'s verification section) — a successful re-import and
   rewire is not itself proof the rewiring is correct.

## A manifest earns its keep past a couple of consumers

For more than a couple of import sites, track per definition: the source
notebook's path, the interface table above as last measured, every consumer
that imports it, and the date/build each consumer was last re-verified
against that interface. "The source path is still in a consumer's metadata"
is not evidence that consumer is current — it just means nothing has
overwritten that field; only a re-check (step 6 above) is evidence. This
mirrors `ntop-assembly-modeling`'s manifest guidance at the part-boundary
level — this is the same discipline applied to the underlying import
mechanics.
