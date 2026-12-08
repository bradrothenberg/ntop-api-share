---
name: ntop-notebook-report
description: Generate a custom block analysis report for a .ntop file through the Notebook API — summary counts, sections with block counts, custom blocks used in the main workflow, the custom block dependency tree, and native block counts. Use when the user asks to analyze, summarize, inventory or report on a notebook's blocks or custom blocks, or wants "the notebook report" / "custom block analysis" for a .ntop file. The whole process is a deterministic script; run it, don't reproduce its reasoning.
metadata:
  release: external
  audience: public
---

# nTop notebook report

One command does everything:

```bash
python skills/ntop-notebook-report/scripts/analyze.py "<file.ntop>" [-o out.md] [--author "Name"]
```

Default output is `<file>_report.md` next to the `.ntop`. Don't re-derive any of the
analysis by hand or poke the console to double-check it. The script is the process.

## Before running

- **It needs an nTop build with the Notebook API and its SSH console**, with a notebook open,
  the **Python Console panel open**, and the SSH key set up as in `ntop-notebook-api`
  ("Getting a console"). The script connects with `ssh` to localhost:2222 using
  `~/.ssh/id_ntopcli`. If it exits saying the console isn't reachable, check the panel is
  open, then nTop itself, and retry. Needs `jinja2` and the OpenSSH client (`ssh`) installed.
- **It replaces whatever notebook is open in nTop, discarding unsaved work, without asking.**
  If nTop might be holding unsaved work, ask the user before running.

## After running

- If the report has a Caveats section, mention it to the user. It lists custom blocks that
  share a display name (`open_custom_block()` can't tell them apart, so their contents may
  have been read from the wrong definition) and any blocks whose function id wasn't found.
  Don't work around either.
- Otherwise just give the user the report path and a one-line summary from its Summary table.

## How it works (for maintenance only)

- `scripts/collect.py` runs inside the console. It opens the notebook and each custom block in turn,
  nested definitions included (`open_custom_block` from inside the parent). It walks every
  block reachable through `get_block_input_meta`, recording ids, sections and top-level
  function ids, then exports the recipe.
- `scripts/analyze.py` fills in nested blocks' function ids from the recipe, matched on block name.
  The API has no call for a nested block's function id. That lookup is the only thing the
  recipe is used for. Then it renders `scripts/template.md` (Jinja).
- The Python Console API exposes no duplicate custom block definitions, so there's no DUP
  tag.
- Native block names are derived from function ids (`point_in_frame` → "Point In Frame") and
  may differ from nTop's UI names.
