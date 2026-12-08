# Parametrizing an existing sketch

For "make these curves parametric" requests on curves that already exist in the
notebook: hand-placed control points, a sketcher's output, or an imported profile.
The goal is a small set of design-intent inputs that reproduce the original exactly
at their defaults and keep its character when they change.

Worked once, on an aircraft forebody profile (two cubic splines joined by a line,
15 parameters, defaults reproducing the original to 1e-4 mm). Treat it as a pattern,
not a rule set.

## 1. Read what's there

Run `ntop-notebook-api`'s [summarize_graph.py](../../ntop-notebook-api/scripts/summarize_graph.py)
with `ntc.ps1 -File`. Note:

- each curve block, its degree, and its control points in order;
- which points are shared between curves (usually a `core.var<point>` that two curves
  reference), since those are the joins;
- which points are anonymous `point<real,real,real>` blocks nested in a `core.list<point>`
  container (`Point List_N` → slot `"0"`, `"1"`, ...). These stay addressable by id for
  wiring.

Record the original coordinates; they're the regression target.

## 2. Work out the shape family before choosing parameters

Compute from the points, not by eye:

- **End tangent angles** of each curve (first and last control-polygon legs).
- **Each join's continuity.** Compare tangent angles across it. A match to within
  rounding means G1 (tangent): enforce it. A clear difference (several degrees) is a
  crease: keep it as an explicit angle parameter. A small mismatch could be either, so
  **ask the user** which joins are meant to be smooth; otherwise a sketching accident
  gets locked in as a feature.
- **Curvature character:** where the control polygon turns one way then the other (an
  inflection), which regions are convex or concave. Parameters should not be able to
  flip these within their documented ranges.
- **Handle lengths** (first and last legs) relative to the segment's length.

## 3. Choose design-intent parameters

Prefer quantities a designer would name over raw coordinates:

| Kind | Example | Why |
|---|---|---|
| One anchor point | nose X, Y | Moves the whole profile. |
| Per segment: run and rise | segment length, height gained | Each segment is placed relative to the previous one, so lengthening one carries the rest along. |
| End tangent angles | start slope, end slope | Directly controls the shape at joins. |
| Crease angle, relative | end slope = next segment's angle − crease | The crease keeps its size when the neighbouring angle changes. |
| Handle "fullness" | handle length ÷ segment run | Dimensionless, so the curve keeps its character when stretched. |

Enforce tangent joins by construction: the next curve's first handle runs along the
previous segment's end direction. That way no parameter can break the join. Put the
suggested range for each parameter in its block comment (`set_block_comment`), and note
which ranges protect the shape family (for example, "keep above X so the region stays
convex").

## 4. Build the math, then drive the existing points

- **Parameters** with `add_real_variable(name, value, units)`. Give angles `deg` and
  fullness no units. Set defaults from the computed values, to enough decimals to
  reproduce the original.
- **Derived values** from scalar `cos<real>`/`sin<real>`/`tan<real>`/`add`/`subtract`/
  `multiply`/`divide<real,real>` blocks (inputs `Operand`, or `Operand A`/`Operand B`).
  Wrap anything used more than once in `add_variable()` (the fan-out rule). Single-use
  intermediates can stay anonymous and nest into their consumer. Put this math in its
  own section and collapse it.
- **Drive the original blocks** rather than replacing them, so downstream consumers and
  ids are untouched: `connect_block_property(var, "", "Point_N", "X")` into nested point
  blocks, and for a shared `core.var<point>`, a new `point<real,real,real>` connected into
  its `Input`. That connect was accepted directly (6.3.3), with no `clear_block_input()`
  needed first.
- Wrap the bulk adds and wires in `with notebook.paused_updates():`.

Check where the parameters actually landed with `list_blocks()`: on 6.3.3,
`add_real_variable(..., section_id=s)` into a section made with
`add_section(before_section_id=...)` put them at the top of the following section in
reverse order. Fix it with a temporary anchor block in the target section and
`move_block()`; wiring survives the move.

## 5. Verify

- **Defaults reproduce the original.** Read each point back with
  `get_block_input_meta(list_id, slot)["value"]` and compare to the recorded coordinates.
  Expect agreement to the rounding of the defaults.
- **Constraints hold under change.** Move one or two parameters well away from their
  defaults (for example an angle by 5–10°), recompute the join angles from the read-back
  points, check that tangent joins still match and creases keep their value, then restore
  the defaults.
- `block_state()` `e_OK` on every curve.
