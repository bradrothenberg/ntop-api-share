# Release table (`release_<ver>.json`)

The release table turns a release's notes into instructions the scripts can follow.
Write one per release, show it to the user, and pass it with `-Release`.

## Format

```json
{
  "release": "6.5",
  "source": "https://docs.ntop.com/Product-Documentation/ntop/release-notes/version-6.5",
  "built_against": "6.5.0",
  "changes": [
    {
      "block": "Boolean Union",
      "from_base": "boolean_union<blend_enum,real_field,list<implicit>>",
      "to": "boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]",
      "notes": "Fixes gradient error with a single body"
    },
    {
      "block": "Curve through Points -> Spline through Points",
      "from": ["curve_through_points<list<point>,bool>[1.0.0]"],
      "to": "spline_through_points<list<point>,bool>[5.20.0]",
      "input_map": {"Points": "Points", "Closed": "Is Closed"},
      "drop_inputs_ok": [],
      "notes": "Renamed; output type changed Curve(old) -> Spline"
    },
    {
      "block": "Offset Profile",
      "from_base": "offset_profile<profile_old,real>",
      "to": null,
      "notes": "Deprecated with no replacement: report only"
    }
  ]
}
```

| Key | Meaning |
|---|---|
| `from` | exact identifiers to replace (any version) |
| `from_base` | an identifier without the `[x.y.z]` suffix. Matches every version of that overload older than `to`, or every version when `to` is a different block |
| `to` | the identifier to swap in. `null` means there's no successor: rows become `no_successor` and the file is reported, not changed |
| `input_map` | old input name → new input name, where they differ. Unlisted inputs map by the same name, ignoring case if needed |
| `drop_inputs_ok` | old inputs that may be discarded. Without this, an old input holding a value with nowhere to go fails the block as `input_dropped` |
| `notes` | carried into the report for the user |

## Building it from the notes

1. **Read the release-notes page** through the nTop docs MCP server: `search_n_top("version <ver>
   release notes block updates")`, then read the whole page with `query_docs_filesystem_n_top`
   (`head -400 /Product-Documentation/ntop/release-notes/version-<ver>.mdx`). Block changes
   sit under "Block Updates", sometimes as a table with old block, new block and change. Also
   check the knowledge-base "backwards compatibility notices" for that version. They list
   blocks nTop upgrades on its own when a file is opened, which the update run records as
   `AUTO_UPDATED`.
2. **For each changed block, find its identifiers** in the registry snapshot (search
   `registry_<v>.json` for the base name, such as `boolean_union<`). Since 5.15, a block's
   version equals the nTop release that changed it, so `[6.5.0]` entries are this release's.
   A rename (Curve through Points → Spline through Points) is two different bases: use `from`
   + `to`.
3. **Check the inputs** when the notes mention input changes. `list_block_inputs()` on a
   throwaway instance of each version gives the exact names; add an `input_map` entry for each
   rename. The block's docs page explains what a new input does and its default.
4. **Leave out** blocks the registry already handles: a plain version bump of the same
   overload with the same inputs. `-Select both` acts on those anyway. Listing them just
   adds notes.
5. Show the table to the user and say which entries came from the notes and which you
   inferred.
