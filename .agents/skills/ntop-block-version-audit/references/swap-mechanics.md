# How a block gets swapped, and why it can fail

The console has no "update this block's version" call (checked on 6.4.3). `nbv_lib.swap_block`
rebuilds the block instead.

## Copying the old block's inputs

The graph walk (`walk_graph`) classifies each input of the old block:

| Kind | What it is | Copied by |
|---|---|---|
| `literal` | a value typed into the input | `set_block_input` with the same units |
| `ref` | a wire to a variable or a top-level block | `connect_block_property(src, '', new, input)` |
| `ref` + `props` | a wire to a *property* (`Body.bounding box`) | same, with the property chain. The live API can't name the property, so it's read from the recipe |
| `owned` | a block sitting inside the input | same call. It moves the nested block into the new block |
| `opaque` | a dropdown, or a number typed into a field input (Blend Radius) | a number is set with `set_block_input` (nTop 6.6+). A dropdown, or a number an older build refuses, is compared through the recipe after the run |
| `empty` | nothing there | skipped |

The recipe (`export_as_recipe(..., recipe_only=True)`) is only read, never imported. Its
block `name`s are the console's block ids, and each block's inputs are listed in
`list_block_inputs()` order. Entries whose function or input count don't match the live
block are ignored.

### Blocks whose function is gone ("Unknown block")

A removed or pre-release version (e.g. `intersect_meshes[6.2.0]` on 6.4.3) builds `e_FAILED`
with "Unknown block…", and the GUI offers no Update button for it. It still lists its inputs
under placeholder names, `Input 0 (<source>)` and `Input 1 (unknown)`, with readable wires.
`map_inputs` maps those **by position** onto the new block's inputs. Unset optional inputs
make `get_block_input_meta` raise (seen on `intersect_meshes[6.3.0]`); they count as empty
when the recipe shows nothing stored there.

While such a block is in the notebook, any save opens the "Save With Failing Function" modal.
So the run swaps the replaceable failing blocks first and holds every save until none are
left. If one can't be swapped, the whole file ends `failing_block_not_replaced`. A failing
block with no replacement in the registry or release table means the file isn't touched at all.

## Putting the new block in place

| Where the old block sat | How |
|---|---|
| inside another block's input or a list slot (`nested`) | connect the new block into that slot. The old block is pushed out to the top level and deleted |
| wrapped by a variable (`var_inner`) | clearing or refilling a variable's `Input` is refused (always, on 6.4.3), so: wrap the new block in a temporary variable, point every user of the old variable at it (blocks *and* other variables, with their property chains from the recipe), delete the old variable, rename the temporary one to the old name. Users holding a list item (`[0]`) can't be re-pointed: `list_item_reference`. Runs outside `paused_updates`, because property wires need a built block |
| a plain top-level block (`top`) | connect it to each block that used the old one, move it to the old one's place, delete the old one |

## Checks after each swap (outside `paused_updates`, so they see real build states)

- the new block builds if the old one did (`e_OK`/`e_WEAK`)
- every block that depended on the old one still builds if it did before
- every wire landed (`get_block_input_meta(...)["type"] == "block"`)
- literal input values and scalar outputs match the old ones. A difference only adds a
  warning, since a new version may change output on purpose

Pass: `save_notebook()` (checkpoint). Fail: `open_notebook(copy)` reloads the last
checkpoint, and the block is marked `NOT_UPDATABLE`.

## Block statuses

| Status | Meaning |
|---|---|
| `UPDATED` | swapped, every check passed |
| `UPDATED_WITH_WARNINGS` | swapped and builds, but something differs: output value or type, a new input left at its default, a dropped input the release table allowed. Review these first |
| `AUTO_UPDATED` | nTop upgraded it when the file was opened. The run saved the file so the upgrade sticks |
| `PARTIAL` | swapped, but an input the console can't set differs from the original. The note gives the exact value to set in the GUI |
| `NOT_UPDATABLE` | not changed. The `code` says why (below) |
| `still_on_disk` | looked auto-upgraded, but the old identifier is still in the saved file, outside the live graph (an embedded custom-block copy or cache). Check that file's custom blocks in the GUI |
| `no_successor` | the release table says there's no replacement |
| `not_in_registry` | this build doesn't know the identifier (removed block, shows as "Invalid Block"). Informational |

## `NOT_UPDATABLE` codes

| Code | Meaning | What the user can do |
|---|---|---|
| `notebook_has_failing_function` | the notebook holds an "Unknown block…" (uninstalled toolkit, removed version) with **no known replacement**. `save_notebook()` would open nTop's **"Save With Failing Function"** modal and block the console, so the file isn't touched | install the toolkit, add a release-table entry for it, or fix in the GUI |
| `failing_block_not_replaced` | an "Unknown block" *with* a known replacement couldn't be swapped, so the file still can't be saved, and nothing else in it was kept | see the failed row's own code. In the GUI: add the new block from search, rewire it, delete the old one |
| `list_item_reference` | the block sits inside a variable that other variables or blocks use by list item (`Splits[0]`). Swapping means recreating the variable, and the console can't create list-item references, so they would end up empty | in the GUI: add the new block from search, drag it into the *existing* variable's slot (the GUI can; the console can't), delete the old block |
| `emptied_variable` | safety net: after the swap a variable that held something was empty. The swap was rolled back | report it: a reference kind the script doesn't know yet |
| `orphan_block` | the block lists no inputs at all, so swapping it would reset everything to defaults | replace it in the GUI |
| `custom_block_internal` | the block is inside a custom block. v1 reports these and doesn't edit them | update in the GUI, or extend the script to `open_custom_block` and swap there |
| `input_dropped` | an old input holds a value and the new version has no input for it | add `input_map` / `drop_inputs_ok` to the release table if that's intended |
| `input_unreadable` | the console raised while reading an input, and the recipe had no answer | manual |
| `input_copy_failed` | setting or wiring an input on the new block raised (type change between versions) | check the release notes for an input type change, map it, or update manually |
| `would_absorb_shared_block` | wiring would move a plain top-level block *into* the new block (`connect_block_property` absorbs a plain top-level source), breaking its other users | wrap that block in a variable in the GUI, then rerun |
| `rewire_failed` | putting the new block into the old one's place raised | manual |
| `build_failed_after_swap` | the new block doesn't build where the old one did. `detail` has nTop's error | usually a real behaviour change: read the notes |
| `downstream_failed` | a block that used the old one stopped building | as above |
| `wire_dropped` | a wire didn't land (a known console failure mode) | rerun once, then manual |
| `add_block_failed` | the target identifier isn't available (licence, typo in the release table) | fix the table |
| `is_variable` / `unexpected_error` | script bug or unexpected state. `detail` has the exception | report it |

## Known limits (v1)

- Equivalence isn't proven. Checks cover build state, wiring, and scalar values only.
- Custom-block internals are reported, not changed.
- Blocks held in the notebook's *inputs* panel aren't listed by `list_blocks()`, so the walk
  can mistake them for nested blocks.
- Comments and visibility are copied. Block names (ids) of non-variable blocks change.
