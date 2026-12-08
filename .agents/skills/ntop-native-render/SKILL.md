---
name: ntop-native-render
description: Test saved nTop geometry rendering with native screenshot commands and scripted cameras. Use for model images without moving the interactive desktop camera.
metadata:
  release: external
---

# Saved-file native rendering

Windows evidence: nTop 6.0.0-rc build 42594, September 2026. The same route
was later tested through a local adapter on 6.1.2. macOS support is unverified.
This is an internal native facility outside the Notebook API.

Resolve the installed application executable. Do not assume `ntopcl` includes
the renderer. On macOS, read CFBundleExecutable from the actual app bundle.
Use a tiny saved scratch notebook with asymmetric, visible geometry first.
Avoid export blocks in that fixture; loading can evaluate them.

Run each phase with a bounded process timeout. Use a fresh output directory.
The following variables are absolute paths on the machine running nTop:

```bash
"$NTOP_BIN" --genScreenshotConfig "$CAPTURE_DIR" 960 540 "$NOTEBOOK"
```

Inspect the fresh `*_camera_config.json`. Its measured schema is
`screenWidth`, `screenHeight`, and `cams`. The generated standard cameras
frame the native bounding box. Named override views can alter the generated set.
Select from the actual camera directions and projections, not a remembered index.

The bundled [scripts/prepare_render.py](scripts/prepare_render.py) lists cameras
and writes a separate configuration for one selected orthographic camera:

```bash
uv run python scripts/prepare_render.py "$CAMERA_CONFIG"
uv run python scripts/prepare_render.py "$CAMERA_CONFIG" --index "$CAMERA_INDEX" --out "$PREPARED_DIR"
"$NTOP_BIN" --screenshot "$CAPTURE_DIR" --renderTestConfig "$PREPARED_DIR/render.json" "$NOTEBOOK"
```

Resolve the helper path relative to this skill directory. The output directory
must not already exist. The helper duplicates the selected camera because a
Windows 6.1.2 test found that native initialization could override capture 0.
Inspect capture 1 for the intended view and verify both images. This workaround
does not establish macOS camera fidelity.

The native configuration uses metres for camera positions and orthographic
extents. Preserve the generated framing for the first test. Set explicit
framing from measured model bounds when needed. Keep image and camera aspect
ratios consistent. Do not guess geometry dimensions or label oblique as isometric.

Verify process completion, logs, fresh PNGs, decoded image dimensions, actual
visible geometry, orientation, clipping, and source hashes. Inspect pixels.
A zero exit code or an existing PNG is insufficient.

This route renders saved state. It does not prove capture of unsaved changes,
the live camera, desktop controls, selection, grids, or active field tools.
Ambient occlusion is a measured configuration option; arbitrary light controls
are not established. Color/visibility generally come from saved display state.

Windows used hidden process startup. A background shell process on macOS does
not establish that the application never takes focus. Measure that separately.
If unavailable, preserve the existing screencapture workflow and report the concrete
renderer limitation. Do not promise a macOS port of the Windows-only viewer.
