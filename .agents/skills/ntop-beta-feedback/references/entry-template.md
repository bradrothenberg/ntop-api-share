# Entry template, privacy scrub and examples

## Contents
- [File header](#file-header)
- [Entry template](#entry-template)
- [Field rules](#field-rules)
- [Privacy scrub](#privacy-scrub)
- [Examples](#examples)
- [Session summary](#session-summary)

## File header

When creating the file, write exactly this, then a blank line:

```markdown
# nTop beta feedback

Notes written by an AI agent while using the nTop Notebook API and its skills.
Entries are meant to contain no customer data. Review and edit this file before
sharing any of it; sharing is optional.
```

## Entry template

Append entries newest last. Use every field; write `none` or `n/a` rather than
dropping one. Kinds: `Wrong`, `Stale`, `Missing`, `Surprising`, `Workaround`, `Worked`.

```markdown
## <YYYY-MM-DD> · <Kind> · <API call or skill>
- **Version:** <nTop release version, e.g. 6.3.1, or "unknown">
- **Where:** <API call name, or skill name › section>
- **Expected:** <what the docs, skill or a reasonable user expected>
- **Happened:** <what actually occurred; exact error text or return value, redacted>
- **Repro:** <shortest call sequence using generic stand-ins, or "n/a">
- **Workaround:** <what worked instead, or "none found">
- **Impact:** blocked | slowed | minor | positive
- **Confidence:** high | medium | low
```

## Field rules

- **Title:** the current date, the kind, and the one API call or skill the entry is
  about. One finding per entry.
- **Where:** be specific enough to act on. "`set_block_input`" or
  "`ntop-notebook-api` › Driving it over SSH", not "the API".
- **Expected vs Happened:** separate fact from inference. What the console returned is
  fact. Your guess about why goes in a clearly marked `Guess:` clause at the end of
  `Happened`.
- **Exact text:** quote error strings and return values after redaction. Paraphrasing
  loses the part someone would search for.
- **Repro:** at most a few lines. Use generic stand-ins: a unit sphere, `block_a`,
  `10 mm`. It must make sense without the user's notebook.
- **Workaround:** for recipe JSON, always say why: `recipe JSON, because <the missing
  command or capability>` or `recipe JSON, for version control`.
- **Impact:** `blocked` = couldn't proceed without help; `slowed` = cost extra
  attempts; `minor` = cosmetic or easily avoided; `positive` = for `Worked` entries.
- **Confidence:** `low` if you saw it once, in one configuration.

## Privacy scrub

Before writing any entry, check each field for the items below and replace them.

| Remove | Replace with |
| --- | --- |
| Full file or folder paths, usernames, machine names | `<path>`, or just the file extension (`a .ntop file`) |
| Part, assembly, project, company or customer names, in text, block names or comments | `part_a`, `block_a`, `<name>` |
| The user's real dimensions, coordinates, loads, material data or other design values | Generic stand-ins (`10`, `unit sphere`) |
| Geometry data, mesh or file contents, notebook or recipe JSON | A one-line description of its shape (`a list of 3 bodies`) |
| Keys, tokens, license information, email addresses | Omit |
| Block ids and other generated identifiers | Keep only if they're needed to understand the error, else `<id>` |

Error text often contains paths or names: redact those parts and keep the rest. If an
entry can't be made useful without private details, shorten it to what you can state
safely and set `Confidence: low`, rather than including them.

## Examples

Invented for illustration. Don't copy their content into a real file.

**Wrong, with exact evidence:**

```markdown
## 2026-10-15 · Wrong · list_available_blocks
- **Version:** 6.3.1
- **Where:** `ntop-notebook-api` › Finding blocks
- **Expected:** the filter string is a prefix match, per the skill.
- **Happened:** `list_available_blocks('sphere')` returned identifiers that only contain
  `sphere` mid-name, e.g. `fit_sphere<points>`. Guess: it is a substring match.
- **Repro:** `notebook.list_available_blocks('sphere')`, check whether every result starts with `sphere`.
- **Workaround:** filtered the returned list in Python.
- **Impact:** minor
- **Confidence:** medium
```

**Surprising:**

```markdown
## 2026-10-15 · Surprising · set_block_input
- **Version:** 6.3.1
- **Where:** `set_block_input`
- **Expected:** an error when a value of the wrong type is passed.
- **Happened:** the call returned normally; the input kept its old value, and the block
  later showed a build error about a missing input.
- **Repro:** `notebook.set_block_input('<id>', 'Radius', 'ten')`, then read it back with `get_block_input`.
- **Workaround:** read every input back after setting it.
- **Impact:** slowed
- **Confidence:** high
```

**Worked (positive signal):**

```markdown
## 2026-10-15 · Worked · ntop-notebook-api
- **Version:** 6.3.1
- **Where:** `ntop-notebook-api` › Reference material
- **Expected:** n/a
- **Happened:** the guidance to check `block_state` after wiring caught a silently
  failed connection before later blocks were built on it.
- **Repro:** n/a
- **Workaround:** n/a
- **Impact:** positive
- **Confidence:** high
```

**Recipe JSON used because a command is missing:**

```markdown
## 2026-10-15 · Missing · notebook display name
- **Version:** 6.3.1
- **Where:** no API call; expected something like `set_notebook_name`
- **Expected:** a way to set the notebook's display name (which becomes a custom block's name) through the live API.
- **Happened:** no call exists, so an empty recipe carrying only a `displayname` was imported.
- **Repro:** n/a
- **Workaround:** recipe JSON, because there is no call to set the notebook's name.
- **Impact:** slowed
- **Confidence:** high
```

**Bad version of the first entry** (don't do this): `## Wrong · API / the skill's filter docs seem off, worked badly on my
bracket part at <home folder>\...`. It has no version, no specific call, no evidence, and it
leaks a path and a part name.

## Session summary

Only on the user's request. Append to the file and show the user the new section.
Keep it under about 15 lines, generic and free of private details:

```markdown
## Session summary · <YYYY-MM-DD>
- **Version:** <as in the entries>
- **Skills loaded:** <names of the skills loaded this session>
- **Entries this session:** <n> (<count by kind, e.g. 2 Wrong, 1 Missing, 1 Worked>)
- **Biggest friction:** <the one or two entries with Impact blocked or slowed, one line each>
- **What worked well:** <one line per Worked entry, or "nothing notable">
- **Open questions:** <anything unresolved, or "none">
```
