---
name: ntop-view-state
description: Set an nTop notebook's camera, per-body visibility/colour/transparency/display style and section membership by patching the saved .ntop file directly, with no running nTop. Use to hide/show or colour a body, move a block between sections, or frame the camera on a known bounding box. Offline counterpart to `ntop-notebook-api`.
metadata:
  release: external
  audience: public
---

# nTop notebook view state (offline, file-level)

The technique here is editing a saved `.ntop` file's binary container directly, with
nTop closed. The container format has been independently derived and confirmed by
parsing and byte-exact round-tripping several real `.ntop` files — read-only, no
mutation attempted yet. Treat the container format and JSON shapes in
[the container format reference](references/container-format.md) as **confirmed reads**;
treat the edit recipes in [what each edit looks like](references/edits.md) as still a
**hypothesis** — writing a real camera/visibility/section change and verifying it in
nTop hasn't been done yet on the build this was derived against. Re-verify both against
whatever build and files you actually have before trusting them.

## Why this exists

The live Notebook API generally cannot: read or set a body's visibility or colour (an
isolate-style call, where available, is one-way and destructive, not a toggle); move a
block between sections or create/delete a section (a recipe import always lands new
blocks in the first section); or set the camera reliably (an in-GUI camera-JSON
copy/paste shortcut, where one exists, can stop responding after repeated use).
Newer builds close some of these gaps live: `get_block_visibility()` /
`set_block_visibility()`, `delete_section()`, and, on builds with the view API,
`view.get_camera()` / `view.set_camera()`, and from nTop 6.6 `view.set_color_rgb()`
(colour and transparency) and `view.set_display_style()` (see
[`ntop-view-api`](../ntop-view-api/SKILL.md)).
Prefer those whenever the running build has them; this skill is for the saved file
with nTop closed, or for what an older build's live API can't do. GUI
automation, where available, hits the same walls from the other side — it can move the
*view* but has no first-class visibility/colour setter either.

All four of these are stored in the saved `.ntop` file as plain JSON chunks inside a
documented binary container. Editing that file directly sidesteps every one of those
walls. The tradeoff: it's mutating an undocumented binary format instead of calling a
supported API, so back up before writing and verify a round trip before trusting the
writer.

## Before trusting any of this

- **The round trip is proven on the read side, not the write side.** Parsing and
  reserializing real files unchanged came back byte-exact, both by keeping the original
  table bytes and by rebuilding the table from scratch from parsed fields — so the
  container model is solid for *reading*. One write is now verified: a same-length
  `display_style` edit (see [edits.md](references/edits.md)) reopened cleanly in nTop
  6.4.3. Nobody has yet written a size-changing content change (a
  different camera, a flipped visibility flag, a reordered section) and confirmed nTop
  still opens the result. Do that check — round trip on the *edited* file — before
  trusting a real mutation.
- **Back up before any in-place write**, same as any binary-format edit: keep the
  original until the edited file has actually been reopened in nTop and confirmed intact.
- **Never patch a file nTop currently has open.** A live process holding the file can
  overwrite your edit on its next save, or the reverse.
- **Don't assume chunk type case, or the exact chunk name set, holds on a different
  file.** `json`/`JSON` case has been observed to vary within a single file; a much
  larger or differently structured notebook (custom blocks, more section levels) may
  surface chunk kinds not covered here.

## Reference material

The byte-level container layout — header, chunk table, per-chunk schema, and the
specific chunks that carry camera/visibility/section state — is in
[the container format reference](references/container-format.md). The actual edit
recipes — what fields to change for a camera move, a visibility/colour/transparency
change, or a section reorder — are in [what each edit looks like](references/edits.md).
Load whichever one the task actually touches.
