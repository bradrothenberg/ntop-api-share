---
name: concorde-renders
description: How the Concorde beauty renders and flow renders are made with Omniverse Kit (scene preparation, render bodies, glazing, livery, exterior details, skin detail, nozzle section, shots, local queue, composite), including the headline picture in the view of the 1985 air-to-air photograph. Use this for any request for a picture, still, clip, turntable, livery change, window or door detail, or "make it look like the photograph", and before a render job is started on the workstation.
metadata:
  release: external
---

# Renders

Renderer: Omniverse Kit (RTX path tracing, OptiX denoiser), headless, on the workstation GPU or on the GCP render VM.
Kit setup, clips, camera paths and video encoding: skill `concorde-omniverse-video`. The movie: skill
`concorde-field-movie`. Full record: `render/README.md` (pipeline section 1, commands section 2, final scenes section 14, headline picture
section 15) and `mdao/RENDER_NOTES.md` (render body, nozzle, skin detail, what is ASSUMED).

## Pipeline

```
render body + render nacelle -> prep.py (layers: glazing, details, livery, skin) -> build_usd.py (stage)
   -> render.py (frames, by shot of shots.py) -> post.py or air_composite.py (stills in render/out)
```

- `render/shots.py` is the one shot list: scene, visible layers, light rig, attitude and camera of each still and clip.
- A scene is a folder `render/work/scenes/<scene>/` with layer files and `scene.json` (the record of how it was made).
- The render body must have clean thin edges and the current model hash (skill `concorde-bodies-and-meshes`).

## Final scene of a revision

```
uv run python render/record_scene.py v14 --style gboad        # render/work/scenes/final_v14_gboad, about 17 minutes, GPU
uv run python render/record_scene.py v14 --style heritage
bash render/queue_record_local.sh test   final_v14_gboad
bash render/queue_record_local.sh stills final_v14_gboad      # render/out/final_v14_gboad_<shot>_4k.png
uv run python render/check_stills.py "final_v14_*_4k.png"
```

`record_scene.py` makes the fine patches (wing tip closeout, nose strake) and calls `prep.py` with
`--nacelle ... --nacelle-metal --details --livery --window-frames --fine-patch ... --skin`.

Change one layer of a prepared scene on the processor, without a new scene: `render/reglaze.py <scene>` (glazing),
`render/reskin.py` (skin), `render/rejoint.py` (joints), `render/relivery.py <scene> --style <style>` (livery),
`render/recolour.py` (one ink colour), `render/flat_panes.py <scene>` (one normal for each flat pane).

## Headline picture

An own render in the view and the light of the 1985 air-to-air photograph by Adrian Meredith.

```
bash render/queue_air_local.sh dome   final_v14_gboad final_v14_heritage
bash render/queue_air_local.sh test   final_v14_gboad
bash render/queue_air_local.sh stills final_v14_gboad
```

Settings by environment variable: `CONCORDE_AIR_CAM` (camera fit), `CONCORDE_AIR_SUN=<azimuth>,<elevation>`,
`CONCORDE_AIR_LOOK` (`render/air_look.py`). `CLAUDE.md` gives the set for each picture (for the picture that must
match the photograph: scene `final_v16b_gboad85`, camera `marks`, sun 336,26, look `photo3`).

- Fit the camera to marks with known body stations (windows of the scan), not to outline points alone
  (`tools/detail/air_camera.py`, `tools/detail/air_camera_marks.py`).
- Compare a new picture with the photograph in body stations before a still is rendered (`tools/detail/air_sideview.py`).
- Write the dome map again after a change of the sky or of the sun, before the renders.
- The sun direction, the sun colour and the sky values are ASSUMED picture settings. Say so.

## Rules of the pictures

- Gear, nacelles and glazing look close to the real aircraft, not like placeholders.
- Stations of doors, windows, hinge lines and joints come from the scan. A value that is not measured is marked ASSUMED
  in the code (`render/details.py`, `render/glazing.py`, `render/livery.py`) and in `render/README.md`.
- Port and starboard differ: do not mirror the starboard doors.
- No drawn joint ends in open skin. Control surface lines meet in full corners and end clean at the trailing edge.
- Skin detail is subtle: a joint is a thin line a little darker than the paint. Compare a check frame with a photograph
  before the 4K stills.
- Livery by use (`render/prep.py --livery --livery-style <style>`): `heritage` for the paper (no airline or manufacturer
  marks), `gboad` and `gboad85` for the aircraft as built, `speedwing` for designs of the study, `prototype` for the
  scenes of 2026-11-15. Every mark is own geometry.
- Picture detail (nozzle buckets, tip closeout, rivets, door seams) is not geometry: no revision and no CFD body has it.
- A figure of the geometry shows the model on a render body, not a preview mesh.

## Copyright

- The 1985 photograph is a copyrighted picture and is reference only. It stays in `.local/hero_ref`. It is shown only
  where the user decided so (`report/overlays` with a copyright note in each caption, and the field construction movie).
  A public showing needs a licence. Read the entry in `CLAUDE.md` before the photograph goes into any new file.
- The paper uses own renders and own plots only.

## Running on the workstation

- One render queue at a time. `.local/render.lock` exists while Kit runs; the lock has no owner check, so do not start
  a second copy of a queue.
- Do not run a model evaluation or a mesh export during a render: both use the GPU. Use `FIELDLAB_DEVICE=cpu` for a
  small evaluation that cannot wait.
- Start Kit from a shell that is not sandboxed: a sandboxed process cannot follow the extension links of Kit.
- The queue skips a shot that has frames. Move the frame folders away after a change of a scene.
- A render is resumable: a frame with a PNG and a timing record is skipped.
- Look at each still at full size (close views of the nose, the tips, the nozzles, each corner of the control surface
  lines) before it is called done. `check_stills.py` finds stills with a black area.

## Render VM

`render/gcp/vm.sh start <minutes>`, `push.sh`, `ssh.sh`, `pull.sh`, `vm.sh stop` (`render/README.md` sections 2 and 7).
One gcloud command at a time, through IAP; the VM ends stopped (skill `concorde-remote-machines`).

## Flow renders

`render/prep.py --run <run> --flow cp vortex friction --planes ...` and `render/particles.py build ...` add surface
pressure, vortex surfaces, friction lines, cut planes and particles of a Styx run with field export. The commands for
each scene are in `render/README.md` section 2.

## Report of a picture

State the revision, the livery, the shot, the projection, what is ASSUMED, and known faults that are still in the still.
