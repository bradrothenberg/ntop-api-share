# Batch probing (temporary workaround)

> **Temporary.** Remove this file, [scripts/batch_probe.py](../scripts/batch_probe.py) and
> every pointer to them across all skills (grep `batch-probing` and `batch_probe`) once list values can be set and read
> directly. Observed on 6.4.0-rc.

## The problem

Checking a field at many points (verification grids, sweeps, seam checks) one point at a
time through `evaluate_field<real_field,point>` costs ~0.1 s per round trip: 1000 points is
~100 s, and a large grid can stall a session for many minutes.
`evaluate_field<real_field,list<point>>` does all the points in one build, but the console
can't feed it or read it back:

- Setting any `list<...>` input → `has type "list<point>", which cannot be set yet; only
  "real", "vector", "point", "bool", "integer" and "text" parameters can.` Passing `'mm'`
  instead raises `... carries no unit, so its value cannot be given in mm`. That is the same
  limit, not a units problem, so don't chase units.
- Reading any list output → `has type "list<real>", which cannot be read yet`.
- `core.list<T>` exposes slot `"0"` only, so building a literal list means one
  `append_to_list()` per item.

**Rule: for more than ~20 points, use [scripts/batch_probe.py](../scripts/batch_probe.py)**,
not a loop of single-point probes and not a hand-built chain. It puts lists across the
boundary as files (or, for small sets, text), which can be set and read, and lets nTop's
own blocks parse them.

```powershell
.\ntc.ps1 -File scripts\batch_probe.py
.\ntc.ps1 -File my_probe.py      # builds pts, calls v = batch_probe('Body', pts), prints a summary
```

`-Lines` run before `-File`, so load the script first and call it in a later session or
from your own `-File` script. Keep the values in the console and print summaries, not
10,000 numbers.

- `body_id` must be a **named variable** (fan-out rule). Points in mm, values in mm, same order.
  That assumes a length field. The file route exports SI base values and multiplies them by
  `scale=1000`, so for a unitless field (a `sin`, a ratio) pass `scale=1`: otherwise
  0.479 reads 479.
- The script checks `body_id` exists before adding anything, and deletes what it added if
  a build fails partway.
- One hidden helper chain per route (`BP ...`) is built on first use and shared by every
  body. Each call points its field input at `body_id`, so probing many bodies costs one
  build: on 6.5.3 a new body cost ~0.16 s against ~0.9 s for the first. An earlier version
  built a chain per body, which cost ~4.5 s each on a large notebook. Because the chain checks
  its wiring on every call, it also follows a body variable that was deleted and recreated
  under the same name. Before, such a chain stayed `e_DIRTY` and returned nothing.
- Remove them with `batch_probe_remove()` when done; `BP Length Unit` goes too once no
  file-route chain is left, so the notebook is as it was. `batch_probe_remove(body_id)`
  removes only that body's own chain. Those are the per-body chains `_bpf_ensure(body,
  workdir)` still builds for callers that probe several bodies
  with one points file in a single rebuild, plus chains left by the earlier version.

## Routes

| Points | Single-point loop | `route='file'` (default) | `route='text'` |
|---|---|---|---|
| 1,000 | ~100 s | 0.12–0.26 s | 0.25–0.35 s |
| 50,000 | ~80 min | 0.75–2.4 s | 6.6 s |

Ranges span two sessions on the same machine. Plus a one-time chain build per notebook, ~1 s
(file, including the recipe) or ~2 s (text). Single-point time at 50,000 is extrapolated.

**Text keeps the list inside the notebook, and that slows everything down.** With a
20,000-point text chain present, the nTop UI lagged, building the file chain took 90 s
(1.2 s without it) and each file probe took ~4 s. Use `route='text'` only for a few hundred
points, when temp files aren't wanted, and call `batch_probe_remove()` straight after.

**File (default).** Python writes a CSV → `import_points` → `evaluate_field` +
`point_map` → `export_point_map` → Python reads the CSV. The notebook only holds two path
strings. Files go in `<tempdir>/ntop_batch_probe` (override with `workdir=`). It costs
one recipe import per notebook. Its catches, handled by the script:

- `file_path` can't be set; a connected `core.var<text>` holds each path.
- `unit_length_enum` left unset keeps the import `e_DIRTY` with no error, so a shared
  `BP Length Unit` variable (mm) feeds it. On 6.6+ the script sets that enum directly.
  Older builds refuse enums, so there a one-variable recipe seeds it (see
  [enum recipe](verification-and-recipe-import.md#recipe-import-fallback-only)). Log that
  once per session as a recipe workaround, not on every call.
- `export_point_map` writes points in the chosen unit but **values in metres**
  (14 decimals, ~1e-11 mm).
- The export file can be stale or half-written right after the set. Call `block_state()`
  on the export block, then read, and check the row count.

**Text (small sets only).** Per axis, text `"x0,x1,..."` → `split_text` → `scalar_from_text` (a
`list<text>` into its `text` input list-processes to `list<real>`) → ×1 mm (it's unitless,
and `point` rejects that) → `point<real,real,real>` → `list<point>`. Back out through
`text_from_scalar` (Reference 1 mm, Precision 17) → `concatenate` → one text read. Full
double precision. The three text sets must be inside `paused_updates()`, or each one
rebuilds the chain with mismatched list lengths (~10× slower).

**Table (fallback, not scripted).** Files too, but no enum or recipe: `import_table` → 3×
`extract_column` → same parse as text; out through `text_from_scalar` → `column_from_text` → `table_from_columns` (one
column connects straight in) → `export_table`. No enum or recipe, full precision, ~2.5×
slower than the file route at 50k.

## Other list values

The same tricks read any short `list<real>` (a property, a list-processed result): wire
it into `text_from_scalar` (Reference = the unit you want) → `concatenate`, wrap that in a
variable, and read the text. To set one, set text into `split_text` → `scalar_from_text`
and connect that where the list is needed. For long lists, go through files instead
(`export_table` / `import_table`, or the point-map blocks above) so the data stays out
of the notebook.
