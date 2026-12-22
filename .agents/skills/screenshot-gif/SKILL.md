---
name: "source-command-screenshot-gif"
description: "Migrated source command `screenshot-gif`"
metadata:
  release: external
---

# source-command-screenshot-gif

Use this skill when the user asks to run the migrated source command `screenshot-gif`.

## Command Template

# Screenshot GIF Maker

Build a pyautogui-based screenshot capture script for animating nTop (or any GUI app) by looping numeric input fields and capturing frames.

## When invoked

Ask the user:
1. What fields are being animated (e.g. Factor, Iteration, Rotation)?
2. What is the sweep range and behavior for each (e.g. 0->1->0, 1->20->1, 0->359)?
3. Which monitor is the app on? Run the monitor detection script to find coordinates.
4. How many frames total?
5. How long to wait after each field update (render/mesh-load delay)?

Then generate the script and the `mpos.py` helper. Always use the patterns below.

---

## Core Patterns

### Monitor detection
```python
uv run --with screeninfo python -c "
from screeninfo import get_monitors
for m in get_monitors():
    print(f'Monitor: x={m.x}, y={m.y}, w={m.width}, h={m.height}, primary={m.is_primary}')
"
```
REGION = (monitor.x, monitor.y, monitor.width, monitor.height)

### Field coordinate helper -- c:\tmp\mpos.py
```python
import pyautogui, time
fields = ["Field1", "Field2", "Field3"]  # customize
for field in fields:
    print(f"Hover over '{field}'...")
    time.sleep(3)
    pos = pyautogui.position()
    print(f"  {field}: x={pos.x}, y={pos.y}\n")
```
Run with: `uv run --with pyautogui python c:\tmp\mpos.py`

### Screenshot (always use ImageGrab -- pyautogui screenshot is black on secondary monitors)
```python
from PIL import ImageGrab
left, top, w, h = REGION
img = ImageGrab.grab(bbox=(left, top, left + w, top + h), all_screens=True)
img.save(f"{IMAGE_PREFIX}{str(n).zfill(4)}.png")
```

### Field input (triple-click selects existing value, then type+Enter)
```python
def type_field(x, y, value):
    pg.click(x, y)
    pg.click(x, y)
    pg.click(x, y)
    pg.typewrite(str(value) + '\n', interval=INTERVAL_DELAY)
```
Only call `type_field` when the value actually changes -- use a `prev_value` guard.

### Factor sweep shapes
```python
# 0 -> 1 (N frames)
factors = np.round(np.arange(0, 1 + STEP/2, STEP), 10)

# 0 -> 1 -> 0 (N frames, hits exactly 0 and 1)
factors = np.round(np.concatenate([
    np.linspace(0, 1, 181),
    np.linspace(1, 0, 180)[1:]
]), 4)

# Symmetric over TOTAL_FRAMES (any count)
half = TOTAL_FRAMES // 2
factors = np.round(np.concatenate([
    np.linspace(0, 1, half + 1),
    np.linspace(1, 0, half)[1:]
]), 4)
```

### Iteration linked to factor (2->20->2 with factor)
```python
iteration = 2 + round(18 * float(factor))  # pure function, no state needed
```
Or trigger at specific factor thresholds:
```python
ITER_TRIGGER_FACTORS = np.round(np.arange(0.05, 1.0, 0.05), 2)
trigger_set = set(ITER_TRIGGER_FACTORS)
# in loop:
if round(factor, 2) in trigger_set:
    iteration = iteration + 1 if iteration < MAX_ITER else START_ITER
```

### Resume from a specific frame
```python
START_FRAME = 0  # set > 0 to resume after a crash

for n in range(START_FRAME, TOTAL_FRAMES):
    ...
```
Since all parameters are computed from `n` (not accumulated state), resuming is safe -- just set START_FRAME and nTop will be updated on the first frame.

### Delay strategy
- After **iteration change** (mesh/geometry reload): 60-120s
- After **factor/rotation change** (render update): 0.5-2s

---

## Full script template

```python
import numpy as np
import time
import pyautogui as pg
from PIL import ImageGrab

# --- Screen Resolution ---
IMG_WIDTH  = 1920
IMG_HEIGHT = 1200

# --- Animation ---
TOTAL_FRAMES = 360

# --- Resume ---
START_FRAME = 0

# --- Capture Settings ---
ITER_DELAY_SECS   = 120.0
FACTOR_DELAY_SECS = 1.5
INTERVAL_DELAY    = 0.05
IMAGE_PREFIX      = 'frames_'

# --- UI Coordinates (use mpos.py to find these) ---
ITER_X,   ITER_Y   = 0, 0   # TODO
FACTOR_X, FACTOR_Y = 0, 0   # TODO
FOCUS_X,  FOCUS_Y  = 800, 600
REGION             = (0, 0, IMG_WIDTH, IMG_HEIGHT)

# ---

half    = TOTAL_FRAMES // 2
factors = np.round(np.concatenate([
    np.linspace(0, 1, half + 1),
    np.linspace(1, 0, half)[1:]
]), 4)

print(f"Total frames: {TOTAL_FRAMES}, starting from: {START_FRAME}")
pg.click(FOCUS_X, FOCUS_Y)
pg.click(FOCUS_X, FOCUS_Y)


def type_field(x, y, value):
    pg.click(x, y)
    pg.click(x, y)
    pg.click(x, y)
    pg.typewrite(str(value) + '\n', interval=INTERVAL_DELAY)


prev_iteration = None

for n in range(START_FRAME, TOTAL_FRAMES):
    factor     = factors[n]
    iteration  = 2 + round(18 * float(factor))
    factor_str = f"{factor:.4f}"

    if iteration != prev_iteration:
        type_field(ITER_X, ITER_Y, iteration)
        prev_iteration = iteration
        time.sleep(ITER_DELAY_SECS)

    type_field(FACTOR_X, FACTOR_Y, factor_str)
    time.sleep(FACTOR_DELAY_SECS)

    left, top, w, h = REGION
    img = ImageGrab.grab(bbox=(left, top, left + w, top + h), all_screens=True)
    img.save(f"{IMAGE_PREFIX}{str(n).zfill(4)}.png")

    print(f"Frame {n:03d}: iter={iteration:2d}  factor={factor_str}")
```

---

## GIF assembly (after capturing frames)

```python
import imageio, glob, os

frames = sorted(glob.glob("frames_*.png"))
images = [imageio.imread(f) for f in frames]
imageio.mimsave("output.gif", images, fps=24)
print(f"GIF saved: {len(images)} frames")
```

Or with ffmpeg for better quality:
```powershell
ffmpeg -framerate 24 -i frames_%04d.png -vf "scale=1920:-1" output.mp4
```
