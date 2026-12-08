---
name: ntop-capture-image
description: Workaround, superseded by `ntop-view-api`; prefer that skill for any camera or screenshot work. Use this only when the console has no `view` object (older builds). Exports images of a live nTop viewport by driving the GUI's Capture Image command after framing it with a named view, zoom, or block selection. Windows only.
metadata:
  release: external
  audience: public
---

# Capturing images from nTop

> **Workaround skill, superseded where the build has the view API.** Builds that bind a
> `view` object in the console (`'view' in globals()`) have native camera and screenshot
> calls: `view.set_camera()` and `view.screenshot()`, covered in
> [`ntop-view-api`](../ntop-view-api/SKILL.md).
> Use those instead; they are deterministic, need no GUI focus, and don't touch
> selection or visibility. This skill drives the running nTop GUI through Windows UI
> Automation and is brittle by nature (it depends on GUI layout and Qt accessibility
> quirks). Keep it only for builds without `view`.

One PowerShell entry point, [scripts/capture.ps1](scripts/capture.ps1), frames the
viewport and saves an image through Windows UI Automation. Today it is the only route to
a picture. **It needs an unlocked desktop**: the other verbs bring nTop to the front
themselves, but if `state` reports an empty foreground ('' on top: a locked or
remote-disconnected session), every verb fails with "not in the viewport context menu",
so stop there and ask the user. Run it from
any directory:

```powershell
powershell -File skills/ntop-capture-image/scripts/capture.ps1 state
powershell -File skills/ntop-capture-image/scripts/capture.ps1 view front zoom capture front.png
powershell -File skills/ntop-capture-image/scripts/capture.ps1 select Torus_0 zoom capture torus.png
```

**Verbs chain** left to right in one process, sharing one UIA connection and one focus
grab, so compose the whole task into one invocation. A failure prints `FAILED:` plus any
open panels, stops the chain, and exits non-zero.

| Verb | Does |
|---|---|
| `state` | foreground, open panels/prompts by name, popup menus, save dialogs, canvas rect |
| `view <home\|top\|front\|right\|N>` | apply a named view (rows 0-3, user views after) and close the panel |
| `zoom` | Zoom To Fit; frames the **selection** if a block is selected, else the whole scene |
| `select <name>` | select a block by *object* name (not function name) via the Outline search |
| `isolate` | isolate the selection. **One-way** |
| `capture [out.png]` | right-click → Capture Image: nTop's own render export at full render resolution, gimbals and selection highlight off |
| `dismiss` | close whatever panel or prompt is open |

Options: `-ExePath <nTop.exe>` (pick one instance when two are running).

The only image source is nTop's Capture Image export. The skill never grabs pixels off
the screen, so it cannot pick up other windows or desktop content.

## Rules that save time

1. **A silent no-op means a hidden prompt.** nTop raises prompts (Save Changes, etc.) as
   in-window panels that no window-handle query sees, and while one is up every click and
   hotkey is swallowed without error. Run `state`, then `dismiss`.
2. **Never trust `select` until the image shows the right body.** It has grabbed the wrong
   body with no error. Open the `capture` and look at it before using it; if the
   picture is wrong, suspect the selection before the geometry.
3. **Order the chain deliberately.** `zoom capture` frames everything; `select X zoom
   capture` is a close-up of X. Put `isolate` last, because it cannot be undone short of
   reopening the file or fixing each block's visibility by hand.
4. **Render size follows panel state.** Opening the Outline sidebar (any `select`) shrinks
   the canvas, so captures after it in the same chain come out smaller. For reproducible
   sizes, close the sidebar first or capture before selecting.
5. **Keep the scene light.** Roughly ten or fewer displayed implicits was workable; hide
   or isolate construction results first. Imported CAD, points and curves don't count.
6. **Open and read every image you produce.** A reported path is not proof of a correct
   picture; check framing, cropping and the actual target. If `capture` reports no file
   written, run `state` before retrying, because a stuck Save dialog compounds.
7. **Don't disturb the user's work.** This changes the live view and, with `isolate`, the
   visibility state. Save first, and prefer a scratch copy for heavy view prep. Opening
   or creating a notebook through the API discards the live one without confirmation.

## Getting block names

The GUI exposes no readable block names. List them through the Notebook API
(`ntop-notebook-api`), then pass the object name to `select`. Search is a substring
match: `Torus` matches every `Torus_*`, and the verb warns when it took the first of
several.

## Related skills

- `ntop-view-api`: native camera and screenshot calls. Use it instead of this skill on
  any build whose console has `view`.
- `ntop-view-state`: set camera, visibility and colour offline by patching the `.ntop`
  file. Use it when you need an arbitrary camera or a non-destructive visibility set that
  this skill's named views and one-way isolate cannot give. Its write recipes are still
  unverified.
- `ntop-notebook-api`: block names and graph work; never use the GUI for those.

Detail on why the verbs are built this way, the save-dialog traps, and PowerShell
gotchas is in [references/gui-notes.md](references/gui-notes.md). Read it before changing
the script or working around a failure.


## Additional notes

The sections below were only in the copy at `.claude/skills/ntop-capture-image`. They are kept as written.

### Choosing shot or capture

- `capture` for deliverables: clean render, no UI chrome, full resolution.
- `shot` for quick looks while iterating. It grabs what is physically on screen, so nTop
  must be in front and nothing may overlap the canvas.
