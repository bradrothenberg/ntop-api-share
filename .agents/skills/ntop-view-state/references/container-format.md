# Container format (confirmed by reading real files)

```
header (16 bytes, fixed):
  bytes 0-7   b"MAGIC%$1"
  bytes 8-15  u64 LE — count of top-level chunks (NOT a literal "\n" —
              a file with exactly 10 top-level chunks has byte 9 == 0x0A,
              which prints as "\n" if you're eyeballing raw bytes; it's a
              count, not a marker)

chunk table (variable length, starts at byte 16):
  repeating 24-byte entries: u64 LE start_offset (8 bytes), THEN
  name (16 bytes, null-padded) — offset-then-name
  start_offset is relative to the first chunk's own MAGIC@@9 marker,
  and that marker position scales with table size (observed at 536 /
  416 / 320 bytes across different files) — never assume a fixed offset
  table ends with a sentinel entry: empty name, start_offset ==
  file_length - first_chunk_offset (i.e. EOF), then zero-padding out
  to the first real chunk. The header's chunk count == the number of
  real (non-sentinel) table entries.

each chunk (128-byte header, fixed, confirmed across every chunk sampled):
  b"MAGIC@@9"(8) + type(16, null-padded) + name(16, null-padded) +
  size(8, u64 LE) + padding(80, always zero) + payload

  payload depends on `type`:
    "json" or "JSON" (case varies WITHIN THE SAME FILE — never assume
      one case) -> payload is `size` bytes of raw JSON
    "ntopfn"       -> payload is 0 bytes inline; `size` just spans the
      following fn/leaves/index sibling group, not needed to parse
    "obj_container" -> payload is a fixed 8-byte stub (u64 LE, value 8
      in every sample); the real content is in the json/index chunk
      immediately following it
```

The file is one flat, linear stream of these chunks — "nesting" (a block group's
`fn`/`leaves`/`index`, or `sf0`/`inp0`/`main` families) is a naming/ordering convention,
not a byte-level container relationship. The very first chunk is typically named
`turhe`, payload `{"turver": [5, 44, 2]}` or similar — an nTop format-version marker.

## Chunks relevant to view-state editing

- **`main` → `fn`** (there's one `main`/`fn` pair per top-level block group, e.g.
  `sf0`/`inp0`/`main`): top-level keys are `code`, `def`, `dependencies`, `fninf`,
  `output`. Block id `100` is confirmed as the root `core.group<any>`; `inputs` list
  order corresponds to the section/tree order.
- **`sections`**:
  `{"decorations":[{"name","description","collapse"},...], "poles":[0, n1, ..., N]}`.
- **`open`**: a flat **list** of `{"collapsed", "modelIndex", "relativePath", "uiid"}`
  objects — `relativePath` is a *field* (not a dict key) holding a `"100_<i>_..."`-style
  path string.
- **`view`**: a list, one entry per body:
  `{"attributes":[...], "id", "modelId", "opacity", "transparent", "visible", "wireframe"}`.
  **`id` is a small integer matching a block's numeric `id` in that block group's
  `main→fn` `code` list** (verified: view ids matched `code` entries by name) — **not**
  a body-name string. Match by integer id against `code[].id`, then read `code[].name`
  off the same entry for a human label.
  Each body's `attributes` list holds `{"id", "name", "type", "value"}` entries. Seen on
  a file saved by nTop 6.4.3 (`turver` `[6,4,2]`), one sphere per display style:

  | `id` | `name` | `type` | `value` |
  |---|---|---|---|
  | 11 | `display_mode` | 2 | `0` on every body seen; meaning not determined |
  | 13 | `color` | 5 | `[r, g, b, a]`, floats 0-1 |
  | 22 | `display_style` | 2 | `0` diffuse, `1` shiny plastic, `2` brushed metal |
  | 14 | `transparency` | 1 | `0` |
  | 15 | `opacity` | 3 | percent, `50` (mirrors the entry's `opacity` `0.5`) |

  The `display_style` mapping was confirmed against the live notebook by hiding each
  body in turn and comparing screenshots (matte, glossy and metallic spheres). Only
  values 0-2 have been seen; there may be more. The entry's `wireframe` flag is separate
  from `display_style`. In that file every body had `transparent: false` even with
  `opacity` 0.5, so `opacity` alone didn't turn transparency on.
- **`viewport`**: keys are `currentPositions` and `savedPositions` (the latter observed
  empty in every file tested). `currentPositions[0]` keys are `orthoState`/`perspState`.
  Per-state schema: `eyePoint`, `viewDirection` (unit vector), `worldUp` (constant
  `(0,0,1)`), `orientation` (quaternion), `isPersp`, `left/right/top/bottom` +
  `nearClip`/`farClip` (ortho frustum), `pivotDistance`.

Not resolved, and not needed for round-tripping: what `obj_container`'s `size` field and
the `cache`/`customColors` chunks (a 16-entry `{r,g,b,a}` colour palette) are actually
used for.
