---
name: ntop-camera-paths
description: Animate nTop's viewport camera from the Python console with ready-made moves — turntable orbit, fly along a curve in the notebook, and look at a point (jump or eased glide) — played live or stepped frame by frame for screenshots, plus a uv/Pillow script that turns the frames into a looping GIF. Use for spinning or flying around a model, presentation camera moves, or turntable/flyover GIFs. Builds on `ntop-view-api` (the `view` object) and `ntop-notebook-api` (console mechanics); load those first.
metadata:
  release: external
  audience: public
---

# Camera paths: turntable, fly along a curve, look at

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

> **Check for `view` first.** The `view` API is not in every nTop build. Before using it,
> check from the console: `'view' in globals()`. If that is `False`, stop: tell the user
> this needs an nTop build with the view API, and do not try to work around it with GUI
> automation unless they ask. If it is `True`, `view.screenshots_available()` says
> whether screenshots work in this run.

`scripts/camera_paths.py` is an importable module of camera moves built on
`view.set_camera()`. The camera rules it relies on (absolute `eye`, `view_width`
turning a perspective eye into a direction, no zoom-to-fit, no FOV control) are in
`ntop-view-api`; the console, block ids and `ntc.ps1 -File` are `ntop-notebook-api`.

Import it once per console session:

```python
import sys; sys.path.append(r"<path-to>/skills/ntop-camera-paths/scripts")
from camera_paths import turntable, fly_along_curve, look_at, frames_to
```

After editing the module, `import importlib, camera_paths; importlib.reload(camera_paths)`
and import the names again; the console keeps the old module otherwise.

## The three moves

| Call | What it does | Key args |
|---|---|---|
| `turntable(target, width=None, ...)` | Orbits `target` about `up` | `elevation`, `seconds`, `turns`, `start_angle`, `projection` ("orthographic" default) |
| `fly_along_curve(curve, target=None, ...)` | Perspective camera along a curve at constant speed | `target` (point, block id, `None` = keep, `"ahead"` = look along the path), `seconds`, `loops`, `samples`, `look_ahead` |
| `look_at(target, ...)` | Aims at `target`; jumps, or glides with `seconds=` | `eye` or `direction` + `distance`, `view_width`, `up`, `projection`, `ease` |

Common to all three:

- **Points are `[x, y, z]` or a point block's id** (a point variable, a curve's
  "max point" wired into a variable, ...), read with `get_block_output_meta()`.
- **Live by default.** The move is paced by wall-clock time, so it takes `seconds`
  even though each `set_camera` costs ~44 ms (about 22 fps at most on build 44305).
  `fps` only caps the rate.
- **`frames=N` steps exactly N cameras instead**, with no pacing, and calls
  `on_frame(i, camera)` after each one. Whole-turn turntables and closed curves skip
  the duplicate end frame, so a GIF loops cleanly.
- **`restore`** puts the starting camera back afterwards (also on Ctrl+C or an
  error). It defaults to `True` for `turntable` and `fly_along_curve`, `False` for
  `look_at`, whose new camera is the point of the call.
- **Each returns the last camera** `set_camera()` reported.

### turntable

- `width` sets `view_width`; `None` keeps the current zoom. In orthographic, only
  the eye's direction matters, so the orbit radius is arbitrary. In perspective
  without `width`, the orbit keeps the current eye–target distance.
- `elevation` is degrees above the plane normal to `up`; `start_angle` is measured
  in that plane from +X (with +Z up). `turns` may be fractional or negative.

### fly_along_curve

- `curve` is a **curve variable's id** or a list of points. A curve id is sampled
  with `sample_curve()`: it adds a temporary length variable and Point along Curve
  block in the curve's section, reads `samples` points evenly spaced by arc length
  (one rebuild each, ~40 ms), and deletes them again. The path between samples is a
  Catmull-Rom spline; 64 samples were within 0.3 mm of the true curve on a 4-point
  periodic spline. Sampling runs before the move starts, so a live flight takes
  `seconds` plus ~1–3 s up front. To skip it on repeat flights, sample once and
  pass both results: `pts, closed = sample_curve("PATH")`, then
  `fly_along_curve(pts, closed=closed, ...)`.
- **nTop's Circle block is a profile, not a curve** (no `length`), so it can't be
  flown. For a closed path use a periodic Spline through Points; a periodic cubic
  through only 4 points can swing well outside them, so look at it first.
- **Wrap a plain curve block in `add_variable()` first.** The sampler wires the
  curve into two scratch inputs, which drops a connection on a non-variable block;
  it checks and raises rather than sampling the wrong thing.
- A closed (periodic) curve is detected from its end points and loops smoothly; an
  open one needs whole `loops` and jumps back to the start each loop.
- **It sets perspective and never passes `view_width`,** so the eye is a real
  position and close passes zoom in. There is no FOV control; the zoom comes only
  from distance.
- `target="ahead"` looks `look_ahead` (a fraction of one loop) further along the
  path: a fly-through rather than a flyover.
- Keep the curve clear of the model: the camera goes exactly where the curve does.
  Check the minimum distance from `curve_path()` samples to the model's bounding
  sphere before capturing.

### look_at

- With neither `eye` nor `direction`, the camera stays put and turns to `target`.
  `direction` places the eye at `target + unit(direction) * distance`; `distance`
  defaults to the current eye–target distance.
- With `seconds > 0` it glides from the current camera: the target moves in a
  straight line, the eye swings around it (direction slerped, distance interpolated
  geometrically), so it doesn't cut through the model. `ease` smooths start and end.
- `view_width` frames a width (and makes a perspective `eye` a direction only, per
  `ntop-view-api`). `projection` switches before the move.

## Making a GIF

1. Capture frames in nTop with `frames=` and `on_frame=frames_to(folder, width, height)`.
   `frames_to` creates the folder and writes `f000.png`, `f001.png`, ... with
   `view.screenshot()`; extra keyword arguments go to `screenshot()`. Send the whole
   capture as one file with `ntc.ps1 -File`. A 24-frame turntable at 400×400 of a
   sphere took 3.7 s; heavier implicits take longer per frame.
2. Assemble outside nTop (the console has no Pillow):

   ```bash
   uv run --script skills/ntop-camera-paths/scripts/make_gif.py <folder> out.gif --size 400 --colors 128
   ```

   `--step 2` keeps every other frame and doubles the frame time, so the speed stays
   the same. Over about 5 MB, some viewers show only the first frame: a 7 MB, 90-frame
   gyroid flyover didn't animate for a user while the same frames at 400 px, every
   2nd frame, 64 colours (1.4 MB) did.
3. Open the GIF (or a few frames) and look before handing it over.

Hide what shouldn't be in the shot with `set_block_visibility()` and restore it
afterwards, but don't hide anything the user asked to keep visible, such as the
path curve itself.

## Examples

Live orthographic spin, framing a 60 mm part:

```python
turntable([0, 0, 0], width=90, seconds=6)
```

Flyover GIF of a periodic curve `PATH`, aimed at the origin (send with `ntc.ps1 -File`):

```python
from camera_paths import fly_along_curve, frames_to
fly_along_curve("PATH", target=[0, 0, 0], frames=90,
                on_frame=frames_to(r"C:\work\fly_frames", 600, 600))
```

Glide to a front view of a point variable over 2 s, and stay there:

```python
look_at("Hub Center", direction=[0, -1, 0], up=[0, 0, 1], view_width=80, seconds=2)
```

Orthographic turntable GIF, 48 frames:

```python
turntable([0, 0, 25], width=110, frames=48,
          on_frame=frames_to(r"C:\work\spin_frames", 600, 600))
```
