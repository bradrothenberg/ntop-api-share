# Blocks, variables, wiring, units and lists

## Blocks and ids

- **Block ids are block names.** Rename a block and its id changes. Always
  use the id returned by `add_block()`, not the one you expected — the
  notebook renames duplicates (`Scalar_0`, `Scalar_1`, ...).
- **A block wired away into someone else's input is still addressable by id
  for reading and setting values, as of build 43079** — `list_block_inputs()`,
  `get_block_input()`, `set_block_input()`, `get_block_input_meta()`,
  `get_block_output_meta()`, `get_block_input_units()`,
  `set_block_input_units()`, `list_block_properties()`,
  `connect_block_property()`, `get_block_visibility()` and
  `set_block_visibility()` all reach a block nested inside another block's
  input or held by one of the notebook's inputs. `block_state(id)` already
  resolved a nested id directly before this build, including its `'error'`
  field. **`delete_block()` and `move_block()` still refuse a nested id** —
  only the value/shape accessors gained reach, not block management. Naming
  anything you'll need to delete or reorder later is still the rule; naming
  purely to keep it *readable* is no longer necessary as of this build.
- `move_block(block_id, targetBlockId, placeBefore=False)` reorders a block
  relative to another and, since the moved block joins the target's section,
  is also how you move a block *between* sections. The moved block keeps its
  id, inputs, connections and build state. Both ids are validated before
  anything moves, so a refused move leaves the notebook untouched, and a move
  to where the block already sits succeeds and does nothing. **Note the
  camelCase keywords** — `targetBlockId` and `placeBefore`; `place_before=`
  raises `TypeError`.
- **`get_block_visibility(block_id)` / `set_block_visibility(block_id,
  is_visible)`** (build 43079+) read and drive a block's eye icon. A block
  with nothing to draw always reports `False`, and asking to show one is a
  no-op success rather than an error. A block wrapped in a variable shares
  the variable's own visibility. An unknown id raises.
  **Visibility budget:** implicit bodies are the expensive thing to render.
  Keep at most **10–15** non-primitive implicit bodies visible at once unless
  the user clearly asks for more. Primitives (sphere, box, cylinder, etc.) and
  other data types (points, curves, meshes, etc.) are cheap, so show as many of
  those as you like. **Scalar fields should always be left hidden**
  (`set_block_visibility(id, False)`), never toggled on.
  **Merge to stay under budget:** parts that share a colour and display style
  can be sharp-unioned (Boolean Union, no blend) into one displayed body, with
  the parts hidden. One body renders much more cheaply than many. Prefer the
  Adaptive render mode (NVIDIA only) for it, since the parts may be small and
  far apart.
  **Hide before the block builds:** call `set_block_visibility(id, False)`
  straight after `add_block()`, before the inputs that complete it are set or
  wired. A block hidden only after it has built has already rendered once, and
  that is the cost you were trying to avoid. The `set_block_visibility`
  docstring says a block that hasn't built has "nowhere to record" the state;
  that's wrong for hiding. A hide set before the build sticks, and the block
  builds hidden.
  **Hiding a variable doesn't hide blocks nested in its inputs** (6.4.3 and 6.5.3). A
  sphere appended into a union stays visible after the variable wrapping the
  union is hidden, and `list_blocks()` doesn't list nested blocks, so a
  "hide every listed block" pass misses them. Dozens of visible nested scalar
  fields have exhausted GPU memory. Hide each block right after `add_block()`,
  before it's wired anywhere. On a notebook you didn't build, walk inputs
  (`list_block_inputs()` + `get_block_input_meta()["blockId"]`) and hide what
  you find. Recipe imports arrive visible, with no recipe key to stop it: hide
  every imported block straight after the import.
- **`move_block_to_input(block_id)` / `move_block_to_body(block_id,
  section_id='')` / `set_block_as_output(block_id)`** (build 43079+) promote
  a top-level block to a notebook input, demote an input (or clear the
  output) back into the body, and make a block the notebook's output. All
  three keep the block's id. `move_block_to_input` refuses a block that's
  already an input and one that isn't top-level. `set_block_as_output` on a
  block that's currently an input auto-demotes it first, but refuses outright
  if the notebook already has an output. Promoting the current output with
  `move_block_to_input()` clears the output designation as a side effect.
  **What can become an input** (6.4.3 and 6.5.3): a literal variable, an unwired
  placeholder, or a variable wrapping a block whose own inputs are unwired. A
  variable already feeding blocks downstream promotes fine. A variable whose
  `Input` is wired from another block is refused with only `Block "<id>"
  cannot be made a notebook input.`: build an interface from literals and
  placeholders, and do the computing downstream of them.
- **A notebook input stops being a variable to most calls** (6.4.3 and 6.5.3). Once
  promoted, `rename_variable()`, `delete_variable()` and `block_state()` raise
  `No variable/block with the id "..."`, and `list_variables()` and
  `list_blocks()` omit it. `get_block_input()`, `set_block_input()`,
  `get_block_input_meta()`, `get_block_output_meta()`, `set_block_comment()`
  and `connect_block_property()` (as a source) still take its id, so check an
  input exists with `get_block_info(id)` (6.5+) or `get_block_input(id, "Input")`. To rename or delete one:
  `move_block_to_body(id)`, edit it, then `move_block_to_input()` again.
  Wiring follows, but the input moves to the end of the interface, so
  re-promote the later inputs to restore their order. `append_to_list()`
  with an input as the source raises `Cycle would be created` where no cycle
  exists: pass it through a `multiply` ×1 wrapped in a variable, and append
  that.
  **`move_block_to_body()`'s return value doesn't match its own docstring** —
  it documents the same `{name, id, funcId}` dict `add_block()` returns, but
  it comes back as `{'name': '', 'id': '', 'funcId': ''}` every time; read
  `list_blocks()` afterward if you need to confirm where the block landed.
- **`move_block_to_input()` frees the promoted block's auto-generated name for
  reuse, and the reuse collides silently.** Promote a fresh, never-renamed
  `core.var<real>` (`Scalar_0`) to an input, then `add_block("core.var<real>")`
  again — the new body block is also named `Scalar_0`, and from then on
  `set_block_input('Scalar_0', ...)` / `get_block_input('Scalar_0', ...)`
  address both of them as one id: a value set through either reads back
  through the other. No error, no automatic rename. Fix: `rename_variable()`
  a block before `move_block_to_input()`, not just when you plan to keep
  referencing it.
- `delete_block()` refuses a variable (use `delete_variable()` — the error
  text names a nonexistent `deleteVariable()`; ignore that spelling), and
  there's no reliable way to tell which is which from a listing — try one,
  fall back to the other.
- **`delete_variable()` on a variable that is still wired downstream succeeds
  silently.** The consumer's input reverts to an empty value (e.g.
  `{'type': 'real_field', 'value': None, 'units': 'mm'}`) and the consumer sits
  at `buildState: 'e_DIRTY'` with no `error` key — no warning, no `e_FAILED`.
  Before deleting, check consumers with `list_blocks()` /
  `get_block_input_meta()`, and afterward re-check them with `block_state()`.
- **`delete_block()` on a nested block** (e.g. a sphere sitting in a union's
  `Bodies` list) raises `No block with the id "..." exists`, which reads as if
  the block were gone though it is still there. Evict it first with
  `clear_block_input()` on the parent. Deleting an evicted `core.list<...>`
  container also deletes the blocks held in its slots (as GUI deletion does),
  and the returned dict describes only the container, so move out any child
  you want to keep first.
- **`delete_section(section_id)` deletes a section and everything in it**
  (6.4.0+; absent on 6.3.3, where an empty section has to be removed by the
  user in the GUI). Variables defined there are deleted too, and their
  consumers' inputs are left empty, so move anything you want to keep out
  first. It refuses to delete the notebook's only section. There is no
  section rename on any build.
- `collapse_section(section_id)` / `expand_section(section_id)` fold a
  section's blocks behind its header or back into view — display only, the
  blocks underneath still build and are still reachable by id either way.
  Both are idempotent and both raise on an unknown id. There's no way to read
  a section's current collapsed state back, which is fine since calling the
  "wrong" one is a no-op, not an error. `expand_section` after an API
  collapse has drawn an empty section (blocks still listed; 6.3.3): a manual
  collapse and expand redraws it.
- **`set_block_is_expanded(block_id, is_expanded)`** (6.5+) sets one block's
  expand/collapse toggle, reaching the same ids as `get_block_info()`, whose
  dict (and those from `add_block()` and `list_blocks()`) carries
  `isExpanded`; a variable reports the `isExpanded` of the block it holds.
  Setting the current state succeeds; a floating comment raises `cannot be
  expanded or collapsed`. Display only. Whether collapsing blocks this way
  saves rebuild time like collapsing sections does is unmeasured.

## Updating a block's version

There's typically no single `replace_block(block_id, function_id)` call.
Swapping an old-versioned block for a current one is a manual reconnect, in
one of two shapes depending on where the old block sits:

- **Nested inside another block's own parameter** (a `set_bounding_box`
  wrapping a boolean, a custom-block call's argument): `add_block()` the
  new-versioned identifier, wire its inputs to match the old one, then
  `connect_block_property(new_id, "", parent_id, input_name)` into the exact
  slot the old block occupied. This evicts the old block out to the parent's
  top level (matches the documented "a block sitting in that parameter is not
  destroyed, it is moved out to the top level" rescue behavior), after which
  it answers to `delete_block()`.
- **Directly wrapped by a variable** (`SomeVar = boolean_intersect(...)` with
  nothing in between) is harder: reconnecting or clearing that variable's own
  `Input` slot can be refused outright, even with an exactly type-matched
  replacement. Workaround: rename the old variable to free the name, build
  and wire the replacement, then re-add a variable under the original name —
  anything that referenced it by name resolves through unchanged — and
  delete the renamed-away original.
- **A nested block sitting inside a `list<...>` input needs one more hop to
  find.** `get_block_input_meta(old_block_id, "Bodies")` reports `type:
  "block"` with a `blockId` pointing at the list construct itself, which is
  its own addressable block — `list_block_inputs()` on that id reports one
  entry per slot, positionally named `"0"`, `"1"`, .... `get_block_input_meta
  (list_id, "0")` then gives that slot's actual `blockId`. Chase this from a
  named anchor down rather than trying to reuse ids from an exported-recipe
  dump — **recipe ids and live console ids are different namespaces.**
- **A swap to a new block version copies enums with `set_block_input()` on
  6.6+** (see the enum rules below). Before 6.6 enums couldn't be set or read,
  so a scripted swap had to leave them at the new block's default and flag
  them for a manual re-pick.
- **A `real` wired into a `real_field` input must carry units.** A
  `core.var<real>` set with no `units=` wires without error, then leaves the
  consumer `e_DIRTY` with no error anywhere. `block_state()` on the consumer
  names it: `"'Blend Radius' requires units of length, but received no
  units."` On 6.6+ you can skip the variable and set the number directly with
  `units=` (below). Before 6.6, wiring a variable was the only way.
- **Typed-variable helpers exist as a shorter route to the same wrapper.**
  `add_real_variable(name, value, units)`, `add_point_variable()` and
  `add_vector_variable()` create a named, unit-carrying variable in one call
  (instead of `add_block("core.var<real>")` + `rename_variable()` +
  `set_block_input()`); `update_floating_comment()` edits a floating comment's
  text in place. See api-docs.md for signatures. Units must be ones the
  notebook knows (e.g. `mm`, not compound `kg/m3`).
- **`add_block("core.var<real>")` creates a full top-level *variable*, not an
  anonymous throwaway**, even when used purely as a unit-carrying wrapper for
  one connection. Unlike an anonymous block, it is **not** evicted from top
  level by `connect_block_property()`. Wiring several of these leaves that
  many auto-named `Scalar_N` variables sitting wherever `add_block()`
  defaulted them. Rename them to something that says what they're for, move
  them next to what they feed, and leave a short comment once explaining the
  pattern — otherwise a later reader finds a handful of unexplained bare-zero
  constants with no story.

## Variables

- **`rename_variable(old_id, name)` for a `core.var<T>`; `add_variable(name,
  block_id)` for everything else.** `add_variable()` on a block that is
  *already* a variable wraps it in a *second* variable and the inner one
  keeps its own place in the notebook — so wrapping a fresh `core.var<real>`
  in `add_variable()` leaves a stray `Scalar_0` sitting next to the named
  variable. Wrapping a non-variable block (`abs<real>`, `divide<real,real>`,
  `cube<point,real>`) is correct and leaves nothing behind.
- **`add_variable(name, nested_id)` promotes a nested block in place, wiring
  intact** (6.2.0-rc). A cube and sphere sitting inside a boolean's Bodies
  list each became a top-level variable, placed *above* the boolean that
  consumes them, and every reference followed the block: the list slot
  (`get_block_input_meta(list_id, "0")`) now names the variable, and a
  property wire out of the block (`max point` feeding another block's
  `Center Point`) resolves to the variable too — confirmed in an exported
  recipe. So "name it as a variable" doesn't require rebuilding the
  connections when the block was first wired anonymously. On 6.3.3 it has
  also left the original consumer's input empty with no error, so after
  promoting, re-read each consumer with `get_block_input_meta()` and
  reconnect any input that came back empty.
- `add_variable(name)` with no `block_id` makes an **empty** variable —
  typically `core.var_any<any>` with no `Input` parameter at all, so it can't
  be given a literal value until something is wired into it.
- **A wrapped variable's single input is always named `"Input"`**, whatever
  the wrapped block called its own parameter — `abs<real>`'s `Operand`
  becomes `Input`.
- **`list_block_inputs()` on a variable does not look through to the wrapped
  block's own parameter names** — it reports only `"Input"` (plus the
  trailing output entry). But `get_block_input()`, `set_block_input()`, and
  `get_block_input_units()` *do* look through: calling any of them on the
  variable's id with the wrapped block's own parameter name (not `"Input"`)
  reaches the wrapped block directly. So don't conclude a parameter is
  unreachable through a variable just because `list_block_inputs()` doesn't
  name it — try the wrapped block's own name directly.
- **The look-through stops at lists** (6.4.3 and 6.5.3). Through a variable id:
  `append_to_list()` raises `Block "<var>" has no input named "Bodies".`;
  connecting into a wrapped block's list-typed input (a spline's `Points`)
  raises the same; and a `list<T>` into a wrapped block's scalar input (a
  vector's `X`) raises `Invalid type`, where the same wire into the unwrapped
  block list-processes. **Wire everything on the raw block first and wrap it
  last.** On an already-wrapped block, take the inner id from
  `get_block_inside_variable(var)["id"]` (6.4.0+) and append, wire or
  `list_block_inputs()` on that. The variable still works as the source
  everywhere downstream.
- **Wrapping a *computed* block in a variable makes its current computed
  value readable** via `get_block_input(varId, "Input")` — a variable
  wrapping `divide<real,real>` reports the live division result under
  `"Input"`, not the two operands. This is the main way to read a computed
  value back through the console, worth doing deliberately on any
  intermediate you want to sanity-check.
- **`connect_block_property()` refuses to overwrite a variable that already
  holds a value** — a freshly added `core.var<T>` can arrive pre-filled, and
  connecting into it raises an "already has a value" error. Call
  `clear_block_input()` first, but only after the plain connect fails, so a
  genuine mis-wire still surfaces instead of being masked.
- **`list_variables()`'s `name` field is the type's display name, not the
  variable's actual name** — every `core.var<sphere>` reports `"Sphere
  Variable"` regardless of what it's called. Key off `id`, not `name`.
  `list_blocks()` has the same shape: `name` is the block type's display
  name (`"Rectangular Volume Lattice"`), `id` is the block's own name.
- **A variable whose `Input` wraps a function block can't be cleared or
  re-pointed** (still true on 6.5.3; also seen on typed variables holding an
  import). `clear_block_input(var, "Input")` and `connect_block_property(new,
  "", var, "Input")` both raise `The request to clear parameter "Input" ...
  was not carried out`, and the new block is left as a stray. To swap what a variable
  computes, either edit the wrapped block's own inputs (reachable through the
  variable, see above), or build the replacement as a new variable, rewire
  each consumer to it, then delete the old variable.
- **Unnamed inner blocks keep addressable auto-generated ids** (`result_1163`,
  `Implicit Body_804`, `Implicit Body List_294`). Find one with
  `get_block_inside_variable(var_id)["id"]` (6.4.0+; `None` for an empty
  variable or one holding a plain value), or on older builds
  `get_block_input_meta(var_id, "Input")["blockId"]` (one hop per level), or
  from an exported recipe's `"name"` fields, then edit or wire it by that
  id. This is how to reach a consumer's input when the consumer was never
  named. `list_block_inputs()` on the *variable* only reports `"Input"`, so
  call it on the inner id to get the real parameter names.
- **It has to *wrap* the block — a `core.var<T>` fed by a *connection* reads
  back nothing.** There is no property-value readback in the API generally
  (no `get_block_property`; `list_block_properties()` returns names only).
  What a connected input *can* tell you is that it isn't empty:
  `get_block_input()` on it raises an "is not a ... value" error, where an
  unwired input returns `None` — so that error is the cheap positive signal
  that a property wire took. Verify the geometry itself downstream (build
  state on the consumer) rather than trying to read the coordinate.
- **A variable passes the wrapped block's properties straight through.**
  `list_block_properties()` on a variable wrapping `cube<point,real>` returns
  the same property names as the bare cube, and
  `connect_block_property(cubeVar, "max point", ...)` works. So the fan-out
  rule and property reads compose: name the block, then read properties off
  the name.
- **Every variable defaults to visible in the 3D viewport**, including
  intermediate tool bodies that only exist to feed a boolean. A render
  showing raised bosses instead of cut holes is usually the unsubtracted tool
  body drawn on top of the result, not a wiring bug.

## Wiring inputs

`set_block_input(block_id, input_name, value, units='')` for literals,
`connect_block_property(source_id, property_name, target_id, input_name)` to
wire one block into another (`property_name` `''` means the block's own
output).

- **`property_name` can be a dotted chain** (`"bounding box.max point"`), on
  builds that support it — each name after the first is a property of
  whatever the previous one resolved to. It only extends past the first hop
  when that intermediate itself offers further named properties: `"bounding
  box.max point"` works, but `"max point.X"` doesn't (a `point` has no
  properties of its own) — same error shape as a genuinely wrong first-hop
  name.
- **A variable has none of the wrapped block's own parameters — except on
  the *target* side of `connect_block_property()`, where naming one anyway
  reaches through to the wrapped block**, the same lookup the setters do (on
  newer builds). `connect_block_property(src, '', cubeVariableId, 'Center
  Point')` re-wires `Center Point` through the variable id even when that
  input already held a connection from before the wrap. (The *source* side
  has worked this way all along — see "A variable passes the wrapped block's
  properties straight through" above.)
- **Types that round-trip:** `real`, `vector`, `point`, `bool`, `integer`,
  `text`, with `text` codepoint-exact on non-ASCII, and from 6.6 enums and a
  number in a `real_field`. `file_path` and lists are still refused in both
  directions, with an error naming the supported types.
- **Enums (drop-downs) are read and set directly from 6.6.**
  `get_block_input_meta()` lists `options`, each `{"id", "name",
  "numericId"}` in drop-down order, and `get_block_input()` returns the
  option's name. `set_block_input()` takes the `id` or `name` as a str, or the
  `numericId` as an int. Use the `id` in scripts: names can change.
  - **Names match case-sensitively** (`"ROUNDED"` raises), and a bad value
    raises with every option listed.
  - **`id` and `numericId` can differ.** Blend Type's Continuous is id `"4"`
    but numericId `3`, so `"4"` and `4` aren't the same option. Look them up
    in the metadata; don't guess.
  - **Some options have no `numericId`** (`unit_length_enum`'s `nmi`), and
    `volumetric_rule` ids are GUIDs. Its numericIds follow nTop's enum
    table (21 = Body centered cubic foam), and setting one builds the cell.
  - **An enum variable is `core.var<unit_length_enum>`** (or the type
    you need) from `add_block()`, set through `Input` like any other
    variable. Connect it to feed one value into several blocks.
  - Before 6.6 the console refused enums in both directions. On an older
    build, use the [recipe-import fallback](verification-and-recipe-import.md)
    or ask the user to pick from the drop-down.
  **Known default: a boolean's Blend Type is Rounded** (option `"0"`). 6.6
  reads it back as `"Rounded"`; older builds read `None`. So a smooth union
  needs only a Blend Radius, no enum change.
- **A `real_field` input takes a plain number from 6.6**, with `units` like a
  `real` (`set_block_input(union, 'Blend Radius', 3)`). `get_block_input()`
  returns the constant, or, when a `real` feeds it, that real's value. When
  another block's computed field feeds it, it returns `None`. Before 6.6
  only a unit could be given, so a number had to come from a connected `real`
  (below).
- **No coercion between types.** A float into an `integer`, an `integer`
  into a `bool`, or a number into a `text` all raise and leave the old value
  in place.
- **`file_path` typically cannot be set via `set_block_input()` at all**, on
  any block. The workaround: a `core.var<text>` holding the path string,
  connected in with `connect_block_property()` — text-to-file_path coercion
  through a connection can succeed where a literal set does not.
- A `vector`/`point` is set as a 3-tuple or list and may read back as a
  three-item list even if a docstring says two — trust what comes back over
  the docstring.
- **A `real` connects into a `real_field` input through its `scalar field`
  property** (every real has one), in any order. Use it to drive a boolean's
  `Blend Radius` from a shared variable (and, before 6.6, to set it at all):
  `connect_block_property(realVar, 'scalar field', boolean, 'Blend Radius')`. Connecting the real's own output also works for a single-field
  input like `Blend Radius`. On a field math block it's refused until another
  operand already holds a field (`only fits parameter "Operand A" ... "subtract<real,real>"
  overload`; 6.3.3 to 6.5.3). See `ntop-modeling`'s field-modeling reference.
- **Integer inputs can be driven from a computed real, through a property,
  not a connection.** Connecting a real block's raw output into an integer
  input directly raises `Invalid type`, but every real-valued block exposes
  `round` / `floor` / `ceiling` *properties* (from `list_block_properties()`,
  not `list_block_inputs()`), typed `integer` — so
  `connect_block_property(realId, "round", target, "Count")` succeeds.
  Property names are lowercase and case-sensitive.
- **`clear_block_input()` is how a mis-wire gets repaired.** A property
  reference is dropped and its source block left alone; a nested block comes
  back out to the top level and answers to its own id again; clearing an
  untouched default is a success, not an error; and an input holding a
  variable reference in a live chain clears fine. Recovery from a bad
  connection doesn't have to mean a full rebuild.

## Units

`set_block_input()`'s fourth argument, plus `set_block_input_units(block_id,
input_name, units)` and `get_block_input_units(block_id, input_name)`.

- `units=` says what unit **the passed value** is in, and the notebook
  converts: setting a radius to `1` with `units='in'` reads back as `25.4` in
  a millimetre notebook. `set_block_input_units()` does the same for a value
  already in the input — same quantity, rewritten.
- A unit inside the value string (`"10 mm"`) still errors. The unit goes in
  the argument.
- Dimension mismatches, unknown units, absolute temperatures (`K`) and
  unitless types each raise with a message naming the dimension.
- **`get_block_input_units()` reports the app-wide display unit, not what was
  written.** It answers `'mm'` for any length in a millimetre notebook
  however the value was set. The typed expression may be recorded in the
  GUI's own input box (`1in`, `30cm`, `1rad`), but nothing reads that text
  back from the console — the recorded unit is write-only there. So a
  `set_block_input_units()` call that looks like a no-op through the getter
  probably still worked. **Values read back in the display unit too:**
  `get_block_input()` returned inches for a point set in mm in an
  inch-display session (6.3.3). Check `get_block_input_units()` before
  comparing a readback with what you set.
- **An input with no dimension takes on the dimension of the first unit it is
  given** and is then fixed: a bare, dimensionless real operand that's given
  `'mm'` becomes a length, and then refuses `'kg'`. Worth knowing before
  feeding dimensionless math.
- **Angles are a real dimension.** Trig-block operands and angular-spacing
  inputs typically report `'deg'`, and setting with `units='rad'` converts
  correctly. A manual `degrees * pi / 180` workaround usually isn't needed.
- **Not every angle input has a dimension.** Rotation Transform's `Angle` is a plain
  `real` with no unit, and how it reads `90` depends on how the value arrives:
  - typed in as a number: degrees.
  - set with a unit: refused. `set_block_input(rt, 'Angle', 90, 'deg')` raises
    `carries no unit, so a value for it cannot be given in deg` (6.3.3 to 6.5.3).
  - wired from a unitless variable: **radians**, with no error (6.4.2-rc: it rotated
    (1,0,0) to (−0.448, 0.894, 0)). A hole pattern built that way can come out off by a
    few degrees with the right volume, so only a probe catches it.

  So wire it from a variable created with `units='deg'` (or `rad`), and probe one
  rotated point after building.
- Asymmetry to keep straight: `set_block_input_units()` takes `real` and
  `real_field` and refuses `vector`/`point`; `units=` on `set_block_input()`
  takes `real`, `vector` and `point`, plus `real_field` from 6.6. A
  `vector`/`point` converts but records nothing (its three boxes share one
  expression), so it keeps displaying the notebook's own units.
- **Negate with `multiply(x, -1.0)`, never `subtract(0.0, x)`.** A
  `subtract<real,real>` between a dimensionless literal and a
  length-dimensioned operand may not raise — it can silently compute to
  `None`. A dimensionless `-1.0` multiplied against a length stays correctly
  dimensioned. Treat any `add`/`subtract` with a bare literal on one side and
  a unit-carrying value on the other as suspect.
- **`real_field` inputs (offset distance, blend radius, lattice beam
  thickness, field-math operands) take a length by value from 6.6:**
  `set_block_input(m, 'Operand B', 0, 'mm')` built `max(field, 0)` fine
  (6.6.1-rc). Before 6.6 they refused a value, so a `core.var<real>` with
  explicit units had to be wired in.
- **A dimension mismatch through `connect_block_property()` doesn't raise at
  wire time — only `set_block_input()`'s own value+unit mismatches do.**
  Wiring an already-dimensionless variable's output into a length-typed
  input succeeds silently; the consuming block just sits `e_DIRTY` until
  something evaluates it, and can name the *wrong* block when it finally
  fails (same deferred-failure shape as the fan-out bug in [SKILL.md](../SKILL.md)). This
  can leave a chain `e_DIRTY` *indefinitely*, with no error ever appearing in
  `block_state()`. Give a real-world quantity — size, radius, any length —
  its units where it's created, not as an afterthought once something
  downstream complains. Treat a persistently unbuilt (`e_DIRTY`) node with a
  plausible dimensionless-into-dimensioned wire as a reason to inspect that
  input and its upstream dependencies, rather than waiting indefinitely for
  an error.

## Lists

**Default to list processing for repeated features within a model**
(patterns, arrays, stations) instead of a loop building one block-chain per
item. This doesn't require evaluating an entire parameter study as one large
geometry list — start with one candidate and use sequential, checkpointed
evaluation if the full list exceeds the instance's memory, build-time or
visibility budget.

For an input declared `list<T>`, use an explicit typed container when scalar
coercion isn't supported, even for one item — e.g. a material-properties
input needing `list<isotropic_material_property>` containing one elastic
property. Don't infer general scalar/list compatibility from the "Bodies"-
style exceptions below.

Feeding a `list<T>` into an input whose *declared* type is a plain scalar
(`real` on a multiply block's operand, a point constructor's `X`/`Y`/`Z`, a
cylinder's endpoint, ...) makes nTop **list process**: the whole downstream
chain silently lifts to the list type instead of erroring (`point` →
`list<point>`, `cylinder` → `list<cylinder>`). One block then computes the
result for every item at once — a `list<real>` into a point constructor's `X`
produces `list<point>`; that into a cylinder's endpoints produces
`list<cylinder>`; and that connects straight into a boolean's Bodies-style
list input in a single call, no per-item append loop. A parametric bolt
pattern can be built entirely this way: the same block count whether the
hole count is 6 or 10 — only the index list scales, not the graph. **The
fan-out rule still applies at the list level**: an unnamed block whose
`list<real>` output feeds 2+ inputs still needs `add_variable()` first.

Filling a list input:

- **`append_to_list(source_block_id, target_block_id, target_list_id)`
  places the source block itself, never one of its properties** — so a
  block whose own output is the wrong type can't be appended as-is. In
  practice this rarely comes up: primitives like a cube or sphere (outputting
  `box`/`sphere`) append into a `list<implicit>` Bodies input directly, same
  as dragging them into a boolean union in the GUI.
- **A fresh `list<point>`-style input rejects `append_to_list()` on the first
  item** — "holds no list to append to." Connecting a single item with
  `connect_block_property(item, "", target, inputName)` doesn't fix it
  either; that auto-lifts the item as a scalar and the input ends up "fed by
  a block rather than by a list." The working sequence: build a
  `core.list<T>` container, seed slot 0 with `connect_block_property
  (firstItem, "", container, "0")`, wire the container's own output into the
  target, and every subsequent item then goes through plain
  `append_to_list()`. The container is absorbed into the target and stops
  existing as a top-level id.
- **"Bodies"-style inputs are the exception** and take `append_to_list()`
  straight away on a fresh block, no container — this looks like
  default-empty-list-on-creation for those types generally.
- **Building a literal list from values in code** needs a workaround: a
  fresh `core.list<real>` only exposes slot `"0"`, and neither setter can
  address slot `"1"` directly. Absorb the seeded container into a
  `core.var<list<real>>`'s `Input` — a genuinely list-typed parameter — then
  `append_to_list()` grows it one item at a time.
- **A list is refused wherever a same-named overload takes a list in that
  position**, because that overload means something else (`add<list<real>>`
  sums a list). `multiply`, `subtract`, `divide` and `clamp` list-process; these
  don't. The error names the overload: `only fits parameter "Operand A" of
  block "<id>" if that block is switched to the "add<list<real>>" overload,
  which this call does not do.` Seen on 6.3.3–6.5.3, with workarounds:
  - `add`: `a - (b * -1)`.
  - `min` / `max`, element-wise: `b - clamp(b - a, 0, R)` /
    `b - clamp(b - a, -R, 0)` (subtract only, since `add` is refused), with `R` above the value range. A list against a
    scalar bound is a plain `clamp`.
  - `concatenate` `Text 1`: put the list in `Text 2`, or in `Delimiter` with
    `Text 1 = ""`.
  - Through a `core.var<list<...>>`: use a block whose output type is concrete
    (`filter_points_by_volume<list<point>,...>` rather than a
    `list_interface` one).
  Before wiring a list into any binary block, check `list_available_blocks()`
  for an `op<list<T>>` sibling.
- **`multiply<real,real>` with a list in *both* operands sits `e_DIRTY`
  forever, with no error** (6.3.x). One list times a scalar list-processes
  fine. For an element-wise product, keep one side scalar, or restructure
  the math as a few fixed scalar stations.
- **For the min or max of a list, switch the block's overload** to
  `min<list<real>>` / `max<list<real>>` (also `list<integer>` and
  `list<real_field>`) instead of `min<real,real>` / `max<real,real>`.
- **Deleting a block that sits in a list slot, or `clear_block_input(list,
  "1")`, leaves an empty slot, not a shorter list.** There's no remove-slot
  call. The consumer then sees a
  null item, and an order-sensitive consumer (a parameter list passed to a
  script by index) silently shifts. Rebuild the list: a fresh
  `core.list<T>` seeded at slot `"0"`, `append_to_list()` the rest, then
  rewire the consumer.
- **Repeated features with a variable count: use fixed slots.** Draw slot
  `s` from item `min(s, count-1)` with `core.list_element`, so a 2–4 item
  feature always has 4 slots. Repeats just overlap, and the graph doesn't
  change with the count. This is useful where a block (a spline through
  points) can't itself list-process over the items.
- **A list's value can't be set or read directly.** `set_block_input()` and
  `get_block_input()` handle only `real`, `vector`, `point`, `bool`,
  `integer` and `text` (6.4.0-rc); a list raises "cannot be set yet" /
  "cannot be read yet", even through the wrapped-variable trick. Lists can
  go through CSV files (import/export blocks) or, if short, comma-separated
  text instead; see
  [batch probing](batch-probing.md) (temporary workaround), which also covers
  probing a field at many points. For a quick structural check of
  list-processed math, verify the *scalar* inputs feeding the chain: the
  block count staying constant across different list lengths confirms the
  graph didn't fan out per item.

## Block-specific gotchas

- **Names that don't match a guess** (6.3.3–6.4.2):
  - "Section Body" is `extract_section<implicit,plane,real>[5.20.0]`; a `section_body` mask finds nothing.
  - `circle<point,real,vector>[5.20.0]` outputs a profile with no `length` property.
  - `cone<...>` and `cylinder` return their own type: wire their `body` property into an `implicit` input.
  - `core.if<bool,any,1>` is the scalar branch; its `any` inputs refuse units, so wire named
    length variables into Then/Else instead of literals.
  - A `vector`'s `unit vector` and `length` are properties, not blocks.

- **`text_from_scalar`'s precision is significant figures, not decimal
  places**, and `0` leaves it `e_DIRTY`. Use `3` for something like a NACA
  thickness digit pair.
- **Pick the overload that matches the input's concrete type.** A spline
  into `equidistant_points_on_curve` needs the
  `<curve_interface,real>[5.20.0]` overload. The plain `curve` overload
  doesn't build with it. When a consumer stays `e_DIRTY` after a wire
  "takes", check `list_available_blocks()` for a sibling overload typed
  `*_interface`.
- **`frame<point,vector,vector>` takes Origin, X Axis and Y Axis; Z is
  X × Y.** To point a frame's Z along world +Y (for example a lattice whose
  layers follow a part's build direction), use X = (1,0,0) and
  Y = (0,0,-1). For −Y, use Y = (0,0,1).
- **`rectangular_volume_lattice<implicit,unit_cell_1,...>[1.2.0]`** has the
  inputs Volume, Unit Cell, Unit Cell Size (vector), Frame, Trim and Unit
  Cell Parameter 1. For a `graph_unit_cell`, Parameter 1 is the beam
  thickness (a `real_field`, so wire a length variable). Feed the cell size
  from one length variable into all three components of a
  `vector<real,real,real>` to keep it cubic and parametric.

## Recovering a cleared `list<implicit>` input

`clear_block_input(bi, 'Bodies')` on a list input evicts the list container to top
level as a stray `core.list<implicit>` (e.g. `Implicit Body List_0`), leaving the
input empty, so `append_to_list` then raises "holds no list to append to". Likewise
`connect_block_property(body, '', bi, 'Bodies')` replaces the whole list with that
one body. Recovery: seed slot `"0"` of the evicted container with
`connect_block_property(first, '', container, '0')`, wire the container back into
`Bodies`, then `append_to_list()` the rest. Check with `get_block_input_meta(container,
slot)` that each slot names the intended source. Only `core.list<T>` containers and
block outputs append; a plane's `body` property must first be wrapped in a
`core.var<implicit>`.
