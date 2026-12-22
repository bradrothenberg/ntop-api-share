---
name: ntop-view-api
description: Set nTop's viewport camera, block colors and display styles, and save screenshots from the Python console through the `view` object (`get_camera`, `set_camera`, `screenshot`, `screenshots_available`, `set_color_rgb`, `set_display_style`). Use to frame a model from a chosen direction, color or style bodies, render repeatable PNG images of geometry, or check a build visually. Assumes the console mechanics in `ntop-notebook-api`; load that first for connecting, blocks and visibility.
metadata:
  release: external
  audience: public
---

# Camera, display and screenshots through the view API

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

> **Check for `view` first.** The `view` API is not in every nTop build. Before using it,
> check from the console: `'view' in globals()`. If that is `False`, stop: tell the user
> this needs an nTop build with the view API, and do not try to work around it with GUI
> automation unless they ask. If it is `True`, `view.screenshots_available()` says
> whether screenshots work in this run.

The console binds a second object next to `notebook`: **`view`**, which drives the
viewport. It has `get_camera()`, `set_camera()`, `screenshot()` and
`screenshots_available()`, and from nTop 6.6 `set_color_rgb()` and `set_display_style()`
too ([Display](#display)). Their docstrings (`print(view.screenshot.__doc__)`) are
thorough and are reproduced in the API reference; this skill is what they don't say,
from testing on the build that introduced them (44305, which reports 6.4.0-rc). On a
build without it, `view` is simply not defined (`'view' in globals()` is `False`).

Getting a console, block ids and visibility are `ntop-notebook-api`; this skill
assumes all of it. In particular, send camera and capture code with that skill's
`scripts/ntc.ps1 -File` (one round trip for a whole batch of captures), and get the
extents to frame from its `scripts/summarize_graph.py`, which prints every block's
inputs in one call.

Every `view` call blocks until done and raises `RuntimeError` with a readable reason
on bad input; nothing here fails silently, and a rejected `set_camera()` leaves the
camera untouched.

## Rules that save time

1. **Save the user's camera first, put it back last.** `set_camera(**cam)` with the
   dict from `get_camera()` round-trips exactly, except a straight-down view whose saved
   `up` is along the line of sight: that restore raises, so retry with `up=[0, 1, 0]`.
   After `open_notebook()`, take one throwaway screenshot before the first
   `set_camera()`: the open's own zoom-to-fit can land later and replace it (6.5.0).
2. **Pass an absolute path and an explicit `width`/`height` to every screenshot.**
3. **Open and look at every image you produce.** A returned path proves a file was
   written, not that the framing, visibility or render are right.
4. **Never drive the GUI for framing or capture** when `view` exists.

## Camera

- **`set_camera()` takes any subset and returns the camera it ended at.** Use the
  return value rather than a follow-up `get_camera()`. Each call costs ~44 ms, so pace
  animation by wall-clock time, not frame count (`ntop-camera-paths` does). Points are in the notebook's
  length units, the same as block point inputs; `up` need not be normalized; lists,
  tuples and the dict values from `get_camera()` are all accepted.
- **With `view_width` given, a perspective `eye` is only a direction.** The camera is
  moved along the eye-target line to whatever distance shows that width:
  `eye=[200, -200, 150], view_width=120` came back as `eye≈[119.8, -119.8, 89.8]`.
  Don't read the returned `eye` as where you asked it to be.
- **For orthographic, only the eye's direction matters to the picture.** `view_width`
  sets the zoom; how far `eye` is from `target` doesn't, so a unit direction like
  `[1, 1, 1]` (scaled to sit outside the model) is enough.
- **`view_width` frames the same width in both projections**, so pass it with every
  projection switch for repeatable framing. Switching without it keeps "roughly"
  what was framed, the way the GUI buttons do. A switch can leave ~1e-6 of float drift
  in `target`, so compare cameras with a tolerance, not `==`.
- **A top view needs an explicit `up`.** Setting only `eye` straight above `target`
  while `up` is still the Z axis raises ("up direction is along its line of sight").
  Pass `up=[0, 1, 0]` with it.
- **Standard directions** (eye offset from target; checked against the view cube's
  labels):

  | View | eye − target | up |
  |---|---|---|
  | Front | −Y | +Z |
  | Right | +X | +Z |
  | Top | +Z | +Y |
  | Iso (a new notebook's camera) | (+1, +1, +1) | +Z |

- **There is no zoom-to-fit.** Frame from extents you already know: `target` at the
  center of the region, `view_width` about 1.2× its largest extent across the
  screen. The API can't read a body's bounding box back (`get_block_output_meta()`
  reports no value for a body, and properties such as `min point`/`max point` can't be
  read either), so take extents from the inputs that set them or from the design
  itself.

## Screenshots

- **It returns the absolute path it wrote**, as a string.
- **Relative paths land in nTop's install folder.** A relative path resolves against
  the console's working directory, not your project. The directory has to exist; only
  `.png` is allowed (`.png` is appended if there is no extension); an existing file is
  overwritten without asking.
- **Size defaults to the viewport, which moves.** Without `width`/`height` the image
  is the viewport's current size, which changes with the panels open (530×978 was
  seen with the console docked beside it). Both must be even, from 2 to 8192. (The PR
  description says 16384; the build rejects anything above 8192.) 8192×8192 took
  about 15 s.
- **Aspect ratio changes framing differently per projection.** Orthographic keeps
  `view_width` as the image's horizontal extent at any size, so a taller image shows
  more above and below. Perspective keeps the vertical field of view, so a wider image
  shows more to the sides. Pick the final size before tuning `view_width`.
- **It waits for the model, so you don't have to.** Setting an input and
  screenshotting on the very next line shows the new geometry; no `block_state()`
  polling is needed for the picture. It still doesn't tell you the block built
  successfully: check `block_state()` for that.
- **It shows what is visible.** Use `set_block_visibility()` to choose the bodies in
  the picture (keep `ntop-notebook-api`'s 10–15 non-primitive implicit limit; merge
  same-colour parts into one sharp union to stay under it), and restore what you hid
  afterwards. For a merged body of small, scattered parts, `render_mode="adaptive"`
  (NVIDIA only) is the preferred mode.
- **Defaults are the script's, not the app's:** grid, overlays and selection highlight
  off, ambient occlusion on, background opaque, render mode as the app currently has
  it. The grid's default extent is 100 mm with 25 mm spacing whatever the model
  size; set `grid_size`/`grid_spacing` to suit the model when the grid is meant to
  give scale. `transparent_background=True` writes an RGBA image whose background is
  transparent.
- **`render_mode` matters for implicit bodies only.** A bare sphere and box rendered
  byte-identically in every mode; a boolean union of the two differed in every mode.
  `None` matched the app's own mode (Highest here). A mode other than the app's costs
  two rebuilds of the displayed implicits (into the mode, and back), so set it once
  per batch of captures rather than alternating.
- **Rewiring blanks a result until it rebuilds.** Connecting a different input
  upstream of a displayed result (and connecting it back) leaves the result unbuilt,
  and a screenshot taken then shows nothing. Screenshot before rewiring.
- **Only build what the picture needs.** To screenshot geometry from a notebook that
  also meshes and solves it, clear the downstream mesher's input
  (`clear_block_input(mesher, "Body")`) so changes rebuild the model only, and
  reconnect it in a `finally`.<!-- internal:start --> See `ntop-simulation`'s
  parameter-studies reference.<!-- internal:end -->
- **It raises inside `paused_updates()`.** Take screenshots after the `with` block ends.
  It also raises when the nTop window is minimized.
- **Check `screenshots_available()` first in scripts that might run headless.** It is
  instant and never raises. `True` doesn't promise success (see above for what still
  fails); camera calls work either way.

## Display

From nTop 6.6, `view.set_color_rgb()` and `view.set_display_style()` do what the Display
tab does. Check `hasattr(view, "set_color_rgb")` first on builds you don't know. Tested on
6.6.1-rc:

- **`set_color_rgb(block_id, color)`** takes `"#rrggbb"`, `"#rrggbbaa"`, or a list of
  3 or 4 floats from 0 to 1. A fourth component (alpha) also sets transparency: 1 turns
  it off, anything less turns it on. With three components transparency is left alone.
- **`set_display_style(block_id, style)`** takes `"Diffuse"`, `"Shiny Plastic"` or
  `"Brushed Metal"`, in any case. Anything else raises, listing the three.
- **Both are saved in the notebook.** Colors and styles survived `save_notebook_as()`
  and a reopen. So a script that is only presenting should change a copy, or tell the
  user it changed their colors. There is no getter, so the old color can't be read back and
  restored.
- **They need a block with something drawn.** A number variable or an unbuilt block
  raises (`has nothing drawn in the viewport, so it has no color to set`). A block nested
  in another block's input works, for example a sphere inside a union's `Bodies` list.
- **They don't raise inside `paused_updates()`**, unlike `screenshot()`.
- On builds before 6.6 there is no call for either. Ask the user to set them on the
  Display tab.

```python
view.set_color_rgb(part, "#3366ff")                  # opaque blue, transparency unchanged
view.set_color_rgb(shell, [0.9, 0.9, 0.9, 0.35])     # 35% opaque ghost
view.set_display_style(part, "brushed metal")
```

## Over SSH

Once, a script that included an 8192×8192 capture ended with the SSH session
dropping (`Received disconnect from 127.0.0.1 port 2222:11: Bye Bye`) and no output.
The script had in fact run to completion and written every file. If a long capture
script's session drops, check the output files before re-running. For scripts that
take many or large captures, log results to a file rather than relying on printed
output.

## Examples

One perspective hero shot with a grid for scale:

```python
import os
out = r"C:\work\renders"                      # absolute; must exist
saved = view.get_camera()
view.set_camera(eye=[1, 1, 1], target=[0, 0, 0], up=[0, 0, 1],
                view_width=120, projection="perspective")
if view.screenshots_available():
    view.screenshot(os.path.join(out, "part_iso.png"), width=1920, height=1080,
                    grid="xy", grid_size=200, grid_spacing=20)
view.set_camera(**saved)
```

A set of orthographic views, as one file sent with `ntc.ps1 -File`. `center` and
`width` come from the model's known extents:

```python
import os
out = r"C:\work\renders"
center, width, d = [5.5, 0, 0], 45, 200       # d: any distance outside the model
views = {"front": ([0, -1, 0], [0, 0, 1]), "right": ([1, 0, 0], [0, 0, 1]),
         "top": ([0, 0, 1], [0, 1, 0]), "iso": ([1, 1, 1], [0, 0, 1])}
saved = view.get_camera()
for name, (direction, up) in views.items():
    eye = [c + d * u for c, u in zip(center, direction)]
    view.set_camera(eye=eye, target=center, up=up, view_width=width,
                    projection="orthographic")
    print(view.screenshot(os.path.join(out, name + ".png"), width=1000, height=800))
view.set_camera(**saved)
```
