---
name: ntop-block-version-audit
description: Audit old .ntop notebooks for outdated block versions and update them through the nTop Python Console, marking every block that can't be updated and why. Use after an nTop release (read its release notes, find affected files, update them), or whenever the user wants to find which notebooks use old or deprecated blocks, bulk-update block versions, check a folder of .ntop files against the current build, or get a report of blocks that need a manual update. Requires `ntop-notebook-api` (console mechanics) and `ntop-beta-feedback`.
metadata:
  release: external
  audience: public
---

# nTop block version audit

Each nTop release ships new versions of some blocks, and the notebooks people already have
keep the old ones until someone clicks **Update** on each block. This skill does that for
a whole folder: find the affected files, swap each outdated block for its newest version
through the console, check the swap built, and report what could and couldn't be updated.

**Load first:** `ntop-beta-feedback`, then `ntop-notebook-api` (the console, `ntc.ps1`, and the
API's gotchas). Log API findings as they happen.

There are no result-equivalence tests yet: "updated" means the new block is wired the same way
and the notebook still builds. It does not prove the geometry is identical. Say so in the
summary you give the user.

## Start here: two questions before any work

**1. Ask the user to open nTop and its Python Console.** Everything except the offline scan
runs through the console, and nothing can open it for them. Say it plainly: "Open nTop, open
or create any notebook, then open the Python Console (View → Python Console, or Ctrl+`). Tell
me when it's open." Then check it with a harmless line:

```powershell
..\ntop-notebook-api\scripts\ntc.ps1 -Lines 'import nTopExtension as e; print(e.ntop_version)','print(len(notebook.list_sections()), [len(notebook.list_blocks(s["id"])) for s in notebook.list_sections()])'
```

If that fails, follow `ntop-notebook-api` › Getting a console (panel closed, SSH key) before
going further. If the open notebook has blocks, ask the user to save it or open an empty one:
every audit or update run replaces the open notebook without a save prompt.

**2. Ask which files to work on. Never assume.** Ask whether they want a whole folder, some
files in it, or one file, and get the path. If they give a folder:
- run the offline scan (step 3 below) on it first;
- show what it found: the affected files and their outdated blocks, plus a count of files
  with nothing to update;
- ask whether to update **all affected files or only some**, and let them pick.

Write their choice to a list file (`OutDir\selected_files.txt`, one path per line) and pass
only that to `-Files`. Folders often already hold versioned copies from a previous run
(`*_v2.ntop`, listed in the scan's `versioned_copies.txt`). Ask whether to update the newest version of each file or the originals,
and don't silently include both.

## The pipeline

All scripts are in `scripts/`. Host scripts are PowerShell (don't assume a host `python`);
`nbv_run.py` and `nbv_lib.py` run inside nTop's console. Put outputs in one folder per
release, e.g. `<work>\nbv_6.5`. That folder is `OutDir` below.

### 1. Snapshot the block registry (once per nTop build)

```powershell
.\scripts\run_batch.ps1 -Mode registry -OutDir <OutDir>
```

This writes `registry_<version>.json`, every identifier `list_available_blocks()` offers.
It needs nTop running with the Python Console panel open, and any notebook open.

### 2. Build the release table from the release notes

Release notes name blocks by display name ("Boolean Union"), but the scripts need
identifiers (`boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]`). Read the
notes and write `release_<ver>.json` as described in
[references/release-table.md](references/release-table.md). Sources:

- **nTop docs MCP server** (`search_n_top`, `query_docs_filesystem_n_top`): the release-notes
  page (`Product-Documentation/ntop/release-notes/version-<ver>`), plus each changed block's
  doc page for its inputs and what changed. Read the full page; search snippets cut tables.
- **The registry snapshot**: grep it for the block's base name to get the exact identifiers
  of the old and new versions. Never guess an identifier.

Show the table to the user before running updates. It's the one human-checked input.
Without a table, the scripts still flag every block that has a newer version of the same
overload (`-Select registry`). The table adds renamed blocks, overload changes, input renames,
and blocks with no successor.

### 3. Triage offline (no nTop needed)

```powershell
.\scripts\scan_files.ps1 -Root <folder> -Registry <OutDir>\registry_<v>.json [-Release <table>] -OutDir <OutDir>
```

`.ntop` files hold block identifiers as plain text, so this reads them straight from the
bytes. It handles hundreds of files a minute and writes `scan_blocks.csv` and
`affected_files.txt`. Treat the result as triage: it also counts identifiers that live only
in caches or custom blocks.

Show this list to the user and get their selection (see "Start here").

### 4. Confirm with a live audit (read-only)

```powershell
.\scripts\run_batch.ps1 -Mode audit -Files <OutDir>\selected_files.txt -OutDir <OutDir> [-Release <table>]
```

This opens a **copy** of each file, walks every section, nested block, variable and
custom block, and writes `audit_report.md` / `audit_blocks.csv`. Use it to show the user
the scope before changing anything.

### 5. Update

```powershell
.\scripts\run_batch.ps1 -Mode update -Files <OutDir>\selected_files.txt -OutDir <OutDir> [-Release <table>] [-Select both] [-SaveTo beside|outdir] [-VersionTag <tag>]
```

**The original is always kept, and versions are numbered per file.** Each updated file is
saved as that file's next version, next to it. The original is never opened or overwritten:

```
Wing.ntop      <- untouched (counts as v1)
Wing_v2.ntop   <- this run's update
Wing_v3.ntop   <- a later run, on Wing.ntop or Wing_v2.ntop
```

The number is one higher than the highest `Wing_v<N>.ntop` already in the folder, so it never
overwrites. The filename says only "a newer version of this file". *What* changed goes to
`OutDir\version_history.csv`: source file, new version, nTop build, release table, status,
and each block's old → new version. Point the user to it.

**Pick where new versions go by asking where the files live:**
- **Not in git** (shared drive, local folder): default `-SaveTo beside`, numbered versions
  next to the originals.
- **In a git repo** (`git -C <folder> rev-parse --show-toplevel` succeeds): git already keeps
  the original, so `_v2` files only duplicate it, and they get published with the repo (for
  example a docs repo synced to GCP). Recommend `-SaveTo replace` on a branch: the file is
  overwritten only if git tracks it with no uncommitted changes, and anything else falls back
  to a numbered version. Then review `git diff --stat`, and commit with the block changes from
  `version_history.csv` in the message. `git checkout -- <file>` restores an original.
- **For a trial run, or when unsure:** `-SaveTo outdir` collects new versions in
  `OutDir\updated\` and touches nothing else.

`-VersionTag rel6.5` uses a fixed suffix (`Wing_rel6.5.ntop`) for teams that prefer
release-named files. Tell the user the naming before the run.

Per file: copy it to `OutDir\updated\`, open the copy, then for each outdated block:

1. Add the new version, hidden, and copy the old block's inputs onto it: values, wires,
   nested blocks and property references.
2. Put the new block where the old one was: in the same input slot, under the same
   variable, or wired to the same consumers.
3. Wait for the build and check it: the new block and everything that depended on the old one
   still build, and every wire landed.
4. If the checks pass, save the copy as a checkpoint. If not, reopen the last checkpoint and
   mark the block `NOT_UPDATABLE` with a reason code.

Dropdowns (enums) can't be set from the console, so after the run each dropdown is compared
with the original through an exported recipe (read-only). One that changed makes the block
`PARTIAL`, with the exact option to re-pick. The mechanics and every status and reason code
are in [references/swap-mechanics.md](references/swap-mechanics.md). Read it when a block
fails, before telling the user why.

Results: `update_report.md` (with each new version's path), `update_files.csv`,
`update_blocks.csv`. A file that ends `CURRENT`, `NOT_UPDATABLE` or `ERROR` gets no new
version, since nothing changed.

### 6. Manual fixes feed the skill

Every kind of block the run couldn't fix (`NOT_UPDATABLE`, `PARTIAL`, `no_successor`,
`still_on_disk`) is appended to [manual-fix-log.md](manual-fix-log.md) in this skill's folder:
one entry per (old identifier, new identifier, reason code), or a "Seen again" line if the
entry already exists. Entries hold identifiers, codes and counts only, never file names,
paths or values. The log is how the skill improves: read it before changing the scripts,
and look first at codes that keep coming back.

After reporting, close the loop:
1. Ask the user to fix the remaining blocks in the GUI, and to tell you what they did:
   which button or menu, whether they rewired anything, whether results changed.
2. Write that into the entry's **Manual fix** line in your own words. If it shows how the
   script could do it, fill **Skill improvement idea**, e.g. "the input was renamed X → Y: add an
   `input_map` to the release table", or "the dropdown must be re-picked: option #1 = Smooth".
3. Optionally rerun `-Mode audit` on their fixed version to confirm it's now current.

If the user isn't going to fix them now, leave the entries `_pending_` and say so. Don't
invent a fix.

## Before you run anything

- **`save_notebook()` can open a GUI modal.** A notebook with a block from an uninstalled
  toolkit triggers nTop's "Save With Failing Function" dialog, and the console waits on it.
  The run checks for this before saving and marks such files `notebook_has_failing_function`.
  If a run still stalls with nTop at 0% CPU, ask the user to look for a dialog and click
  **Cancel**. That makes the save raise `Failed to save the notebook (error -1)`, the file
  ends `ERROR`, and the batch moves on.
- **Time one file first.** Opening an old notebook rebuilds it, and some take minutes. Run
  one representative file, then estimate the batch. Run long batches in the background
  and watch `OutDir\logs\*.log` (one line per stage) with `ntop-notebook-api`'s
  `watch_ntop.ps1`. `-TimeoutMin` caps each file (default 30).
- **Scripts load from this skill folder.** `nbv_run.py` exec's `nbv_lib.py` from `skill_dir`.
  If the console can't read files under `.claude` (seen on some machines: `OSError [Errno 22]`),
  copy `scripts\` to a folder outside `.claude` and run from there.

## Reporting back

Give the user:
- counts per file status (`UPDATED`, `PARTIAL`, `NOT_UPDATABLE`, `CURRENT`, `ERROR`)
- the `NOT_UPDATABLE` reasons, grouped by code, with what each means
- the `PARTIAL` list, each with its manual step ("set dropdown Blend Type back to option #1")
- the new version saved for each file, and that the originals are unchanged
- how many manual-fix log entries were added or seen again, and the request to tell you how
  they fixed them (step 6)
- that equivalence isn't verified yet. `UPDATED_WITH_WARNINGS` with "output value changed"
  is where to look first.

Publish `update_report.md` as an artifact if the user will share it with a team.
