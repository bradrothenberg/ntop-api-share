---
name: ntop-notebook-annotation
description: Add block comments, floating comments and variable renames to a .ntop notebook through the Notebook API so it explains itself in-file. Use to annotate, document in place, or clean up an unfamiliar or inherited notebook. Never changes the compute graph.
metadata:
  release: external
  audience: public
---

# Annotating an nTop notebook

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

Turns an unfamiliar or undocumented `.ntop` file into one that explains itself from
inside the file — comments, floating comments, and clear variable names — rather than
depending on a separate write-up. This covers only the comment/rename surface of the
Notebook API; if geometry needs touching too, that's a separate pass under
`ntop-modeling` (see "What this skill does not do" below). If you don't have a
console open yet, see `ntop-notebook-api`'s "Getting a console" section first — that
setup is the same regardless of what you do with the console once it's open.

**Provisional.** This encodes a few completed passes on real notebooks — a real
pattern, not yet a proven one. Where a step below says "so far" or flags an open
question, that's the seam most likely to break on a bigger or stranger notebook. Update
this file from what actually happens on the next pass rather than defending what's
written here.

## The steps

1. **Find the target and snapshot it.** If the user says the notebook is already open,
   don't call `open_notebook()` — it's destructive, discarding whatever's live with no
   confirmation. There's no API call that returns the open file's path; nTop's window
   title shows the file name (e.g. `Cap.ntop - nTop 6.2.0-rc ...`), which is enough to
   locate it on disk. Copy that file somewhere separate before changing anything — it's
   the fallback if a pass goes wrong.

2. **Read the graph from the live listing calls, in one round trip.**
   `ntop-notebook-api`'s [`summarize_graph.py`](../ntop-notebook-api/scripts/summarize_graph.py) walks every section and
   top-level block and prints one line per block: its id, function, build state, whether
   it already has a comment, and its inputs expanded into a nested expression, with
   references to named variables shown as `@Name`. Run it with `ntc.ps1 -File`, or
   `exec(open(path).read())` typed into the panel. That's usually all you need to draft the annotations, and
   it stays small where an exported recipe of a large notebook doesn't.

   **What the listing can't show, so check it before writing comments about it:**
   - **Property references read as the plain source.** An input wired to
     `Height.negative` shows as `@Height`, and the value `get_block_input_meta()` reports
     for it is the *source's* value (+69.85, not −69.85), so signs are invisible. A
     frame's `xy plane` / `yz plane, inverted` show as `@GCS`. A property that's a point
     coordinate (`Point_3.z`) raises `RuntimeError: ... is not a real value`, which the
     script prints as `<wired, unreadable>` (a list feeding a scalar input, e.g. a
     `list<real>` into a point's X, prints the same; other read errors print `<error: ...>`). Any input the script shows as `@Frame`, as an
     error, or as feeding a sign-sensitive dimension should be treated as a possible
     property reference.
   - **Enum inputs** (blend type, shell direction) read back as `None`.
   - **Nested blocks' function ids** — the listing reports a `funcId` only for top-level
     blocks and variables. On 6.4.0+ `get_block_func_id(block_id)` reads any block's,
     including one nested in another block's input or held by a notebook input (a variable
     reports its own `core.var<...>`, not its wrapped block's). On older builds the input
     names (`Center Point=`, `Radius=`, `Operand A=`) usually make the function obvious.
   - **Custom block internals and unused custom blocks.** Untested via the listing
     route: `open_custom_block(name)` then the same script *might* list its internals,
     but that hasn't been tried.

   For any of those, export the recipe (`export_as_recipe(path)`) and read only the
   entries you need — search it for the block's name — rather than reading the whole
   file. In the recipe, a property reference is `{"props": ["negative"], "ref": {...}}`,
   and custom blocks are in `imports` (match `user_func_<uuid>` against
   `imports[].funcId`; `imports[].description` sometimes carries the author's own notes
   worth reusing). On 6.2.0-rc the extended recipe does carry comments, as
   `metadata.description` on each entry, but reading them back through
   `get_block_comment()` / `get_floating_comment()` is simpler.

   **Organizational review, before drafting.** Annotation improves legibility only if the
   named variables are the ones worth reading. From the listing, flag helper names that
   exist just to feed one consumer, and propose a short retained-variable list for the
   user. Suggested hierarchy, top to bottom:
   1. Exposed design controls.
   2. Meaningful shared dimensions or geometry.
   3. Final outputs.
   4. Useful diagnostic readouts.

   One-use arithmetic, point/vector constructors and placement helpers belong nested in
   the input that consumes them, not promoted to top-level variables. Cheap arithmetic
   (doubles, sums, offsets) can be repeated where that removes an administrative name.
   Keep a computation named when its meaning or reuse warrants it; a derived value is not
   automatically a necessary top-level variable. Comment on design intent, not on
   arithmetic the expression already shows.

   Annotation itself stays comment/rename-only, so **don't inline or duplicate blocks in
   this pass.** Report the proposal and, if the user authorizes it, do it as a separate
   `ntop-modeling` pass (see "What this skill does not do"). For the annotation pass
   itself, apply the same thinking to what you do: don't rename or comment every
   intermediate, and group and collapse construction sections where that helps. Keep
   dependency order in any section moves.

3. **Draft the annotations, then batch every write into one script and send it as a
   single round trip.** One set-block-comment / add-floating-comment / rename-variable
   call per thing worth explaining — not every block needs one; a pass-through wire that
   just moves a result forward doesn't need a comment restating its name. Same test as
   commenting code: if a well-chosen block name and its connections already say what's
   happening, leave it alone. Write for a reader with an engineering background — no need
   to explain what a boolean union or a sweep is, only the intent and choices specific to
   this notebook. Keep comments short; a phrase beats a paragraph. Batching isn't
   about round-trip cost — one console call has a small fixed floor regardless of how
   many statements it carries — it's so the whole batch can be reviewed and
   syntax-checked (`compile(open(path).read(), 'x', 'exec')` in the console) before any
   of it touches the notebook. Wrap each call in a small try/except that logs rather than
   stops, so one bad id doesn't leave the batch half-applied with no record of where.
   Address blocks by the `id` that `list_blocks()` reports, not its `name`: on 6.3.3
   `name` is a generic type label ("Scalar Variable") shared by many blocks, and the
   meaningful name *is* the id. **So far the whole pass fit in one script for notebooks
   in the tens-of-blocks range and once at ~165 blocks; whether that holds well past that
   size is untested.**

   Comments and renames can never break the compute graph, so this batch is safe to send
   as one shot without the fan-out/units caution that build scripts need. But a rename
   **does change the id**: `rename_variable(block_id, new_block_id)` renames the id itself
   (a variable's name is the id it answers to), and references from other blocks follow
   it automatically (seen on 6.3.3, every block still `e_OK`). The old id stops resolving,
   so any later call in the same batch, including a comment on that block, must use the
   new name. Do renames last, or key everything after them by the new name.

   **Reorganizing into sections**, if the cleanup calls for it: `add_section(name)`
   appends (don't insert one first — see `ntop-notebook-api`'s blocks-and-wiring reference),
   and `move_block(id, targetBlockId, placeBefore=False)` moves a block next to a target
   in the target's section. `add_floating_comment(comment, targetBlockId='',
   placeBefore=False)` places a comment the same way, next to any top-level block in that
   block's section, so a header goes at the top of a section with
   `targetBlockId=<first block>, placeBefore=True`; `update_floating_comment(id, text)`
   rewrites one later. Only an **empty** section has no target: a new section, or one
   whose blocks were all moved out. Workaround: add a throwaway block into it with
   `add_block('point<real,real,real>', section_id)`, move blocks or comments in relative
   to it, then `delete_block()` it. With no target, `add_floating_comment()` lands at the
   end of the first section, but if that section is empty it went to the top of the
   *second* section instead (6.3.3), so read `list_blocks()` back rather than assume.
   Keep dependency order — put each block below everything it references.

4. **Verify with `block_state()`.** Every top-level block should read `e_OK` and the
   block count should match what it was before. Skip floating comments
   (`funcId == "floating_comment"`) in that loop: `list_blocks()` returns them, but
   `block_state()` and `get_block_comment()` raise on their ids. That's enough for comments, renames and
   moves, which don't touch inputs. Only do a deeper wiring check (recipe diff,
   `get_block_input_meta()` on the affected inputs) if the pass deleted or re-added
   inputs.

5. **Save to a new file — never overwrite the source.** `save_notebook_as(path)`. Note
   this rebinds the live notebook to the new path, so a later `save_notebook()` writes
   there, not to the original. Report what changed (sections, renames, what the API
   couldn't do) in your reply to the user — don't write a separate record file.

## API limits that shape every pass

- **No setter for the notebook's own name/description**, on at least one tested build. A
  file-header floating comment at the top of the first section substitutes.
- **No section rename.** The first section keeps whatever it was called (often
  "Section 1"); a floating comment at its top can label it. Tell the user if they'd want
  to rename it by hand.
- **No call to delete a custom block**, on at least one tested build. An unused custom
  block can't be removed from the console. Mention it in the header comment and to the
  user, and leave removal to a manual pass in the UI.
- Block/floating comments are read/write live only from a certain build onward — confirm
  the build you're on actually supports getting and setting a block comment before
  starting a pass on an older build.

## What this skill does not do

- Doesn't touch geometry, wiring, or block versions. If the notebook also needs old
  block versions swapped (see "Updating a block's version" in `ntop-notebook-api`) or
  values/wiring fixed (`ntop-modeling`), that's a separate pass —
  do it before or after annotating, not interleaved, so the annotation diff stays
  comments-and-renames-only and easy to verify with step 4.
- Doesn't inline, de-duplicate or otherwise restructure named variables. That's the
  follow-up pass the organizational review proposes, done under `ntop-modeling` only when
  authorized. When doing it, the verification bar is higher than step 4:
  - Inspect each variable's actual consumers before removing it.
  - An anonymous computed block must have exactly one consumer. If a computation is
    shared, keep it named or duplicate it per consumer; otherwise you hit the documented
    fan-out failure.
  - Preserve unit-bearing literals and every parametric dependency.
  - Afterwards verify final build states, representative geometry/fit samples against
    the pre-change values, and that changing a control still propagates.
  - Don't assume clearing a wrapped variable Input reliably unwraps it; check the result.
- Doesn't persist the write batch as a reusable function. A one-off edit to a specific
  already-open file can't be safely re-run against that same file a second time, so it's
  dead code the moment it's used — fire it and don't keep it. (The read-only
  `summarize_graph.py` is the exception: it's safe to run on any notebook, any time.)
