# Verifying a build and recipe import

## Verifying the build

- **`get_block_input_meta(block_id, input_name)` / `get_block_output_meta
  (block_id)`** (build 43012+) give one call what used to take several:
  `type` (the declared type, or `"block"` plus a `blockId` when the input is
  fed by another block), `value` (same as `get_block_input()`/what the output
  currently holds), and `units` (only present when the type has one). Use
  `type == "block"` to confirm a wire landed (see the fan-out rule in
  [SKILL.md](../SKILL.md)) without waiting on a build.
  - **A "never touched" input is not the same as an empty one.** A fresh
    block's untouched `real`/`integer`/`bool` input reports its *compiled
    default*, not `None`. `None` can indicate an empty input, an unsupported
    readback type (`list<...>`, a body, an enum, ...), or a silently dropped
    connection (the fan-out bug). Don't read a non-`None` value as proof a
    script explicitly set that input.
  - **`units` has the same display-unit limitation as
    `get_block_input_units()`:** it's the app-wide display unit, not what was
    typed.
  - **It raises instead of describing some inputs.** A scalar input fed by a
    list raises `Parameter "X" of block "<id>" is not a real value.` (6.4.3 and 6.5.3),
    and so (reported on 6.3.3) can an empty optional vector. Wrap meta reads
    in `try`/`except` and read that error as "connected or unset", not as a
    failure, especially in a loop over a whole graph.
- **There's typically no way to read a property's value.** No
  `get_block_property`, and the wrapped-variable trick doesn't reach a
  property (see [blocks and wiring](blocks-and-wiring.md)). Confirm a
  property wire took by the "is not a ... value" error on
  `get_block_input()`, then check build state on whatever consumes it.
- **`block_state(block_id)`** returns `{'blockId', 'buildState',
  'pauseState'}`. `buildState` is one of `e_OK`, `e_UNBUILDABLE`, `e_DIRTY`,
  `e_QUEUED`, `e_BUILDING`, `e_FAILED`, `e_WEAK`; `pauseState` one of
  `e_UNPAUSED`, `e_PAUSED`, `e_RUN_ONCE`. **`e_DIRTY` means unbuilt.
  `e_FAILED` means error.** Do not label an unbuilt block an error or infer
  why it's unbuilt from that state alone. On failure an extra `'error'` key
  carries nTop's own message. An unknown id raises.
- **An unbuilt (`e_DIRTY`) block needs diagnosis before accepting it as a
  result.** A dimensionless real wired into a length input reads exactly
  like a correctly wired graph immediately after building — no exception, no
  `e_FAILED` — until something actually forces the build. Before trusting a
  box/implicit/sphere output that's still `e_DIRTY`, confirm any variable
  feeding a physical dimension (length, angle, ...) actually carries one.
  Also check required typed lists, enums, and nested manual-run state. The
  GUI's blue **?** (if you have GUI access) typically names missing/upstream
  inputs.
- `None` can mean an empty/dropped input or a value type the API cannot
  read; inspect type and connection metadata before concluding which.
- **A Run Command block reports `e_OK` even when the script it ran
  tracebacked.** `buildState` only says the process ran. Have the script
  write a result or sentinel file (or output the notebook reads back) and
  check that, not the block state. A script that silently drops every input
  sample (for example, because an upstream sign convention flipped) also
  shows `e_OK`. Make it fail loudly on empty or degenerate inputs.
- **`list_block_inputs()` appends the block's own output as a trailing
  entry** (`isReturnValue: True`) — `get_block_input()` rejects it, so skip
  it when iterating a block's inputs.
- **Last resort for anything the console genuinely can't read back** (a
  property value, a list's contents, an enum, a connection you need to
  confirm) — exporting the notebook as a recipe (JSON) dumps the whole graph
  including wiring and values. It's a workaround for a gap in the console
  API, not a normal inspection step: say so explicitly when you use it,
  don't reach for it before the console-native checks above.
- **Handed an unfamiliar or half-built notebook (a template, someone else's
  starter file)? Exporting it as a recipe up front is worth the round trip.**
  It's typically the only way to read a variable's floating-comment metadata
  (author's TODOs, per-variable descriptions) and the *current* wiring of
  blocks whose value type the console can't read live (`polycurve`,
  `new_profile`, `bounding_box`, ...) — including telling apart a variable
  that's genuinely empty from one that's already wired to a property
  reference that just hasn't resolved yet (both can read back as `None`
  live).

## Recipe import (fallback only)

A recipe fallback usually means a missing API command: log it with `ntop-beta-feedback`.

Prefer the live editing and deletion workflow in
[SKILL.md](../SKILL.md#preferred-editing-workflow) and
[blocks and wiring](blocks-and-wiring.md). Exported JSON is primarily for
inspection. Keep recipe writes/imports to individual block workarounds the live
API cannot handle, or very large builds with observed performance or reliability
problems that bounded batches and `paused_updates()` do not adequately resolve.
Routine pruning, simplification, or section cleanup should use direct API edits,
not export/filter/reimport reconstruction.

- **Before 6.6 only: a minimal recipe is a working fallback for an enum the
  console can't set directly.** From 6.6 set enums with `set_block_input()`
  and read their options from `get_block_input_meta()` (see
  [blocks and wiring](blocks-and-wiring.md)). Don't use this there. On an
  older build it was confirmed live for a blend-type enum on a boolean union: write
  a minimal recipe JSON containing *only* the enum variable, import it, then
  `connect_block_property()` the resulting block into the target's enum
  input.

  ```json
  {
    "body": [
      {
        "contents": { "type": "blend_enum", "value": { "enum": 2 } },
        "id": "inst1",
        "name": "Sharp Blend",
        "type": "blend_enum",
        "variable": true
      }
    ],
    "description": "", "displayname": "", "inputs": [], "namespaces": [],
    "name": "blend_enum_import", "version": [1, 0, 0]
  }
  ```

  For `blend_enum`, 0 is Rounded and 2 is Sharp (the value above; 6.5.3). Importing
  this adds a new top-level `core.var<blend_enum>` whose live id is
  whatever `name` was given (here `"Sharp Blend"` — not `inst1`, that's
  only the recipe-internal ref). Then `connect_block_property('Sharp Blend',
  '', targetBlockId, 'Blend Type')` — `clear_block_input()` first if
  the target's enum input is already wired to something else. Verify the
  value actually landed (not just that the wire took) by re-exporting the
  recipe and reading the target's enum input back as a reference to a
  variable whose own contents match — `get_block_input_meta()` on the enum
  input can read back `value: None` either way, wire or no wire, so it can't
  confirm this on its own.

  On these older builds, check each enum's own docs page for its index
  mapping before assuming a value. The console there doesn't list it (6.6's
  `options` do).

  **Unit enums take an id, not an index** (`unit_length_enum` and the other
  `unit_*_enum` types, 6.4.0-rc): `"value": { "id": "mm" }`. The `{"enum": <index>}`
  form fails the whole import with `Failed to import the recipe at "...": Error
  adding roots`. An exported recipe that already sets the enum shows the
  right form. A unit enum left unset (e.g. `import_points`' `Units`) reads back
  `value: None` and keeps the block and everything downstream `e_DIRTY` with
  no `error` key, so seed it before expecting a build.

  Not every other enum type takes the `{"enum": <index>}` form either.
  `volumetric_rule` fails with `Error adding roots` (see [blocks and wiring](blocks-and-wiring.md)), so test the
  single-variable import before building a chain that depends on it.

  One recipe import can seed several enum values at once (multiple variables
  in one `body` array). GUI dropdown selection is also a working fallback;
  this is just the one that works unattended.
- Past a few hundred blocks, live calls can slow down sharply and setters can
  flake ("was not carried out") as a race with re-evaluation. The first fix is
  fewer blocks: lists, list-taking blocks and custom blocks in place of flat
  copies (see "Keep the block count low" in the SKILL). A flat top-level notebook of
  250–500+ blocks is almost never the right design. Then use bounded batches
  with `paused_updates()`. For a very large build where those measures do not
  adequately resolve observed degradation, a scoped recipe import remains an
  option. Block count is a warning sign, not an automatic switch to JSON
  authoring or whole-notebook reconstruction.
- **For bulk live edits, prefer `with notebook.paused_updates():`** (build
  43079+) before considering a recipe import — it takes
  autorun and the UI out of the loop for the duration, so a script's edits
  land as one rebuild and one redraw instead of one of each per call, then
  restores both on the way out of the `with` block whether it raised or not
  (prefer this over a bare pause/resume pair, which can leave the app
  disabled if the script raises in between):

  ```python
  with notebook.paused_updates():
      for i in range(100):
          cyl = notebook.add_block(CYLINDER, section_id)
          notebook.set_block_input(cyl["id"], "Radius", 1.0, "mm")
          notebook.append_to_list(cyl["id"], union["id"], "Bodies")
  # Autorun and the UI come back here, whether or not the loop raised.
  ```

  Wrap any loop that adds or wires more than a handful of blocks — the
  payoff scales with how expensive each intermediate rebuild is, not a fixed
  overhead. Measured live on one build, 100-block loops, unpaused vs. paused:
  100 independent scalar variables (cheap to rebuild each time, so pausing
  mostly saves UI redraw) went ~5x faster; 100 cylinders appended one at a
  time into a single boolean union went ~11x faster — unpaused, nTop
  re-solved the boolean of an ever-larger list after *every* append, a cost
  that compounds with list size, while paused it solved once at the end.
  Expect the gap to widen further past 100 blocks for anything with that
  shape (a growing list, a chain of booleans), not stay flat.

  Reads still work while paused and reflect what was set. `block_state()`
  answers without stalling, but an edited block reads `e_DIRTY` until the
  `with` exits (an `e_OK` sphere read `e_DIRTY` after a radius edit inside it,
  6.4.3 and 6.5.3), so check states after the block, not inside it. **An exception
  releases the pause but doesn't roll anything back**: edits made before the
  raise stay in the notebook. Make bulk scripts safe to rerun, and connect
  the new source before clearing the old one. Leaving the block runs the
  deferred rebuild, so the exit can take as long as that rebuild. Calling pause or
  resume a second time without the matching call between them typically
  raises rather than silently doing nothing. `notebook.updates_paused()`
  says whether a pause is currently held. The default pauses both builds and
  UI; `paused_updates(notebook.PauseMode.e_BUILDS)` pauses Autorun but leaves
  the UI redrawing (watch blocks appear without building), and `e_UI`
  freezes the panel while Autorun keeps running.
- **Unpaused, setting an input to the value it already has still rebuilds
  everything downstream.** On a notebook with a mesh-and-solve chain each
  such call cost about 90 s. When applying a set of values, compare with
  `get_block_input()` first and set only the ones that differ, inside
  `paused_updates(notebook.PauseMode.e_BUILDS)`.
- **`get_block_output_meta(name)["value"]` waits until that block is built.**
  Reading downstream outputs in pipeline order is a wait loop in itself, and
  timing each read gives a per-stage build time; no `block_state()` polling
  is needed. Check `block_state()` afterwards for blocks that may have failed:
  its `error` key carries the message.
- **Calls that swap the notebook are refused while paused**, including
  `import_recipe()`, `open_notebook()` and `new_notebook()` (`Cannot import a
  recipe while updates are paused ... Resume first.`). Do recipe imports
  (e.g. an enum seed) *before* entering the `with` block, or after it exits.
- **Recipe literals are SI base units, whatever the notebook displays.** A length
  `{"val": 20, "units": {"length": 1}}` reads back as 20000 mm and still builds
  `e_OK`; write mm / 1000. A length variable `R` = 20 mm is the body item
  `{"contents": {"type": "real", "value": {"isFinite": true, "units": {"length": 1}, "val": 0.02}},
  "id": "i1", "name": "R", "type": "real", "variable": true}` (wrapper as in the enum example). Angles are radians with `{"angle": 1}`; a bool is
  `{"val": false}`; numbers inside a field `expression` are SI too. A real feeding a
  field input is referenced with `"props": ["scalar field"]`. `export_json` also writes
  SI values with no unit. No tried form of a top-level `inputs` item loads (6.3.3):
  keep parameters as variables and promote them live. For any other form, export a
  tiny notebook with `export_as_recipe` and copy it.
- **`ntopcl convert <recipe.json> <out.ntop>`** builds a notebook from a recipe with
  no GUI and runs its export blocks (not in `--help`; 6.3.3). It has returned 127
  after a complete run, so judge success by the output files, not the exit code.
- **Recipe gotchas:** check which section the imported blocks landed in (6.5.3 put them
  in the first section in one session and the newest in another); the recipe's top-level
  `name` is regenerated on import (body items keep theirs), while `displayname`/`description` are kept when
  copied from an export; a recipe's own references only
  resolve within that one import, so a build can't be chunked across recipes
  that reference each other — each import needs its full dependency closure;
  and importing a recipe can overwrite the notebook's own display
  name/description with the recipe's.
- **Block and floating comments are readable and writable live, as of build
  43139.** A get/set-block-comment pair reads and writes the comment
  attached to a block — the speech-bubble "Add Comment"/"Edit Comment" text.
  An add/get/update-floating-comment set covers the separate floating-comment
  object that stands among the blocks rather than attaching to one — it
  shows up in `list_blocks()` with `funcId == "floating_comment"` and is
  removed with `delete_block()`, there's typically no dedicated delete call.
  Setting a comment to the text it already has, or clearing one that's
  already empty, succeeds as a no-op rather than raising; a block wrapped in
  a variable shares one comment between the wrapped block's id and the
  variable's id — write through either, read back through the other. This
  still doesn't reach the *notebook's* own description or a section's
  description on at least one tested build — nothing sets those outside a
  recipe import's side effect of overwriting the notebook-level
  name/description.
