---
name: concorde-omniverse-video
description: How to set up and run Omniverse Kit headless for the Concorde renders and turn them into video (Kit Python environment, USD stage build, render.py and its settings, clips and camera paths in shots.py, the movie turn, the matte pass and composite, frames to mp4 with ffmpeg, the render VM, timings and the Kit traps that were found). Use this for any request to render a clip, a turn, a fly-by or a frame sequence, to install or start Kit on a new machine, to encode frames into a video, or when a Kit render hangs, crashes or gives black or stale frames.
metadata:
  release: external
---

# Omniverse Kit renders and video

This skill is the machine side: how Kit runs and how frames become a video. What the scene holds (livery, glazing,
details, the headline picture and its look) is in skill `concorde-renders`; the movie itself is in skill
`concorde-field-movie`. Full record: `render/README.md` (sections 1, 2, 7, 8, 10.3, 15).

## Pipeline

```
render body + render nacelle (cfd/bodies)
  -> render/prep.py           scene folder render/work/scenes/<scene>/ (layers .npz, scene.json)      CPU, uv
  -> render/build_usd.py      scene.usdc, sky maps                                                     CPU, usd-core
  -> render/render.py         PNG frames + timing receipts in render/frames/<name>/                    Kit, GPU
  -> render/post.py | air_composite.py | film/*.py    stills, composites, mp4                         CPU, ffmpeg
```

`render/shots.py` is the one shot list: scene, visible layer groups, light rig (`env`), attitude, camera, and
`frames` (1 for a still; more for a clip, with the camera eased from the first to the second state of `orbit(...)`:
`az1`, `el1`, `dist1`). Stills are 3840 x 2160 (`STILL`), clips 1920 x 1080 (`CLIP`).

## Set up Kit on a machine

- Kit is the pip package `omniverse-kit` 110.1.5 (the version of the render VM) in its own virtual environment. Set
  `KIT_PYTHON` to the Python of that environment (Windows: `<kit-venv>/Scripts/python.exe`). The scripts have
  defaults for the owner's workstation; set the variable on any other machine.
- NumPy for the Kit Python goes in `render/work/kit_site`, not into the Kit environment:
  `uv pip install --target render/work/kit_site numpy==1.26.4`. `render/local.sh` puts it on `PYTHONPATH`.
- ffmpeg: on `PATH`, or a copy of the `imageio-ffmpeg` binary in `render/work/bin` (the queue scripts add that folder).
- The first Kit start downloads about 2.6 GB of extensions (136 s measured). Accept the EULA by the variable
  `OMNI_KIT_ACCEPT_EULA=yes` (set by `local.sh`).
- Start Kit from a shell that is not sandboxed. A sandboxed process cannot follow the extension links of Kit;
  `KIT_NO_LINKS=1` (set by `local.sh`) copies the extensions in place of links.
- GPU: an RTX card. Measured on an RTX 5000 Ada laptop GPU (16 GB) and a T4 on the VM.

## Run a render

```
uv run --with usd-core python render/build_usd.py render/work/scenes/<scene>      # or: bash render/local.sh build <scene>
bash render/local.sh render <scene> <shot> <out name> [--spp 64] [--width 1920 --height 1080] [--frames 0:120] [--hide-dome]
```

- `render.py` starts Kit with no window, RTX path tracing (`--mode pt`), the OptiX denoiser, 10 bounces, face culling
  for single-sided meshes, tone map op 3. `--mode rt` is the faster real-time mode for checks.
- `--hide-dome`: the dome lights the scene but the camera sees black. Use it for the matte pass of a composite.
- `--set key=value` passes more carb settings.
- A render is resumable: a frame with a PNG and a timing record is skipped. `local.sh` skips a whole shot whose log has
  `RENDER_COMPLETE`. After a change of the scene, move the old frame folder away or use a new out name.
- Logs: `render/work/logs/<out name>.log` and `render/frames/<out name>-kit.log`. `render/work/logs/queue.log` has
  one line for each finished shot.

## Clips and camera paths

- A clip in `shots.py`: give `frames=N` and the second camera state. Render at 1920 x 1080 and 64 samples for motion
  (3 to 5 s for each frame on one GPU, about 15 to 40 min for 240 frames).
- A free camera path (the movie turn): a JSON file of cameras, one for each frame, read through the variable
  `CONCORDE_AIR_TURN`:

  ```
  CONCORDE_AIR_TURN=<work>/turn_camera.json CONCORDE_AIR_CAM=marks CONCORDE_AIR_SUN=336,26 CONCORDE_AIR_LOOK=photo3 \
    bash render/queue_air_local.sh turn final_v16b_gboad85     # frames: render/frames/<scene>_beauty_air_turn
  ```

  The turn is rendered with the dome hidden, and the sky is composited behind it on the CPU (sky plates of
  `render/sky_high.py`, one for each frame), so the sky stays sharp and the grade matches the still.
  `film/field_movie.py turncam` writes the camera path; `turn` and `turnend` composite (skill `concorde-field-movie`).
- Keep the light fixed to the aircraft and move only the camera; the light of a still and of its turn is then the same.

## Frames to video

```
ffmpeg -framerate 30 -i render/frames/<name>/%05d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart render/out/<name>_1080p.mp4
```

- Check the file name pattern of the frame folder before the command (`ls render/frames/<name> | head`).
- `render/post.py` makes the mp4 and contact sheets of the shot list; `render/finish.sh` runs it for a pass.
- Encode once from PNG frames. To add scenes to a finished movie, splice with one filter graph (`film/parts_cut/assemble.sh`).
- Look at the whole video at full size, and at a contact sheet, before you call it done.

## Workstation rules

- One render queue at a time. `.local/render.lock` exists while Kit runs and has no owner check: do not start a second
  queue, and do not start a pilot Kit process beside a running render (it did not start in 600 s and the render took
  twice its time).
- Kit waits while a Styx run uses the GPU (`queue_*_local.sh` checks for `styx_cs`). Do not run a model evaluation or a
  mesh export during a render; for a small evaluation that cannot wait, set `FIELDLAB_DEVICE=cpu`.
- Write shell scripts with LF line ends. A CRLF queue script stops on the VM at its first line.
- Wait on a PID (`kill -0 <pid>`), not on `pgrep -f <pattern>`: the pattern matches the waiting shell.

## Render VM

`render/gcp/vm.sh start <minutes>` (sets a shutdown timer), `push.sh <scenes>`, `ssh.sh "bash /data/concorde/code/remote.sh build|render ..."`,
`pull.sh`, `vm.sh stop`. Project, VM name, zone and bucket are in `render/gcp/env.sh`; read them there, and use
placeholders (`<gcp-project>`, `<render-vm>`, `<zone>`, `<bucket>`) in notes. SSH through IAP only, one gcloud command at a
time, the VM ends stopped (skill `concorde-remote-machines`). After `push.sh <scene>` run `remote.sh build <scene>`:
the queue builds a scene only when no USD file exists, so a changed scene rendered from a stale `scene.usdc` twice.

## Traps found (render/README.md section 8)

| Symptom | Cause and fix |
|---|---|
| Kit hangs before start-up, no log line, no GPU use | 1 in 30 launches. `remote.sh` stops and repeats a launch after 300 s without a start line |
| Segmentation fault, GPU device lost | Friction lines with five translucent shells in one close shot. Not solved: split the layers |
| Vertical horizon | A dome light needs no turn for a Z-up stage |
| Mirrored emissive quad stays dark | Emission is front face only, and of two coincident faces only one is hit: `prep.py` writes both windings 2 mm apart |
| Close view into a duct takes 8 min | Lower `maxBounces` to 5 and the specular bounces to 6 for intake shots |
| Green tint in the clear coat | Bright particles reflect: lower `particle_gain` for close views |
| Black areas in a still | `uv run python render/check_stills.py "<pattern>"` |
| Old picture after a change | Stale frames or stale `scene.usdc`: new out name, new USD build |

## Measured times

| Item | Value |
|---|---|
| USD build, 2.5 to 35 million triangles | 25 to 43 s |
| Kit start and first frame | 22 to 34 s |
| Clip frame, 1920 x 1080, 64 to 128 samples | 2.2 to 5 s (aircraft alone), about 10 s with flow particles |
| Still, 3840 x 2160, 384 samples | about 97 s render, 2.6 to 2.9 min with start-up |
| Swing of the movie end, 109 frames, 1920 x 1080, 64 samples | 3 min with a free GPU (workstation) |

## Report of a render or a video

State the revision, scene, shot or camera path, samples, resolution, frame rate, encode settings, what is ASSUMED
(sun, sky, look), and known faults still in the frames.
