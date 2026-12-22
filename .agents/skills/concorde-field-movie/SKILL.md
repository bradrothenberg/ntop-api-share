---
name: concorde-field-movie
description: How the field construction movie of the Concorde is built (1985 photograph, digital remake, field lines, guides, area chart, design variables, turn in the livery, Mach 2 schlieren end, logo), how its Omniverse turn frames and sky plates are made, how a segment is spliced into a finished movie, and what each build changed. Use this for any request to make, change, extend, cut or encode the movie or a video like it ("new cut of the v16b video", "add a scene", "make the movie for v18", "show the components", "slower turn").
metadata:
  release: external
---

# Field construction movie

Script: `film/field_movie.py` (one Python file, matplotlib frames over Omniverse pictures, ffmpeg encode). Full record:
`film/README.md`, part "Field construction movie" (every build, every setting, what is ASSUMED). Renders inside the
movie: skill `concorde-omniverse-video`. Wording and copyright of a film: skill `concorde-paper-film-reports`.

## Where the newest code is

- `main` has the script of the ninth build (89.6 s: wing sweep row, Mach 2 schlieren end, live sky in the opening
  turn), pushed on 2026-12-05 from the workstation work tree `pr-v16b` together with the two changes it needs:
  `mdao/variant.py` (optional key `sweep_deg`) and `render/sky_high.py` (`Sky.veil_back`). Both are off by default.
- The extended cut of 2026-12-03 (components and scan validation spliced into the 89.6 s master) is in
  `film/parts_cut/` with its own `README.md`.

## Inputs that are not in git

Set them as variables; do not write a machine path into the code.

| Input | Variable | Note |
|---|---|---|
| 1985 photograph | read from `.local/hero_ref/photo_clean.png` | Copyrighted. Reference only (rules in `CLAUDE.md`) |
| Logo animation frames | `FIELD_MOVIE_LOGO` | nTop logo frames 6 to 179 |
| Aeonik fonts | `FONTDIR` and `FONTDIRS` of `film/common.py`; `FIELD_MOVIE_FONTS` for `film/parts_cut` | Licensed fonts. On another machine install them for the user (Windows: `%LOCALAPPDATA%\Microsoft\Windows\Fonts`, the `FONTDIR` of `film/common.py`) |
| Model of a test revision | `FIELD_MOVIE_MODEL=<tree>/model` | Folder with `concorde.py`, `nacelle.py`, `data/tables_<rev>_flight.json`; `mdao/` and `tools/` beside it |
| Mach 2 wave run | `FIELD_MOVIE_SCHLIEREN=<run folder>` | `cs_vol.bin`, `run.json` of a Styx run with a volume export |

All frames, caches and contact sheets go to the work folder `.local/field_movie_<rev>[_marks]`. The mp4 goes to
`render/out/concorde_field_construction_<rev>_1080p.mp4` with a `.verify.json` record beside it.

## Build

```
P="uv run --with pillow --with scipy --with matplotlib --with imageio-ffmpeg --with scikit-image python"
F="FIELD_MOVIE_REV=v16b FIELD_MOVIE_CAM=marks FIELD_MOVIE_SCENE=final_v16b_gboad85 FIELD_MOVIE_SCENE_END=final_v16b_gboad"
A="CONCORDE_AIR_CAM=marks CONCORDE_AIR_SUN=336,26 CONCORDE_AIR_LOOK=photo3"
env $F $P film/field_movie.py all            # fields contours designs areas model check render film
env $F $P film/field_movie.py probe 3 20 41  # single frames at these times and a contact sheet: look before "render"
```

| Command | What it does | Machine |
|---|---|---|
| `fields` | Model field on a grid, cached (264 million evaluations, about 9 min) | CPU |
| `contours` | Level lines in the model frame and in the camera of the photograph | CPU |
| `designs` | Table sets and meshes of the design-variable scene (93 meshes) | GPU |
| `areas` | Area distributions for the section-scene chart | CPU |
| `model` | Pictures of the body mesh for frames with a moving camera (pyvista off screen) | CPU |
| `check` | Pixel distance between the zero level and the matte of the digital picture | CPU |
| `turncam`, `turnsky0`, `turn` | Camera path, sky plates and composite of the opening turn | CPU |
| `schlieren`, `turnend`, `turnsky` | End sequence: schlieren pictures, swing frames, sky plates | GPU, CPU |
| `render` | All frames in parallel processes | CPU |
| `film` | Encode the mp4 and the contact sheet | CPU |

Before the movie can be built, the digital picture of the revision must exist
(`render/out/<scene>_beauty_air_1080.png` with `_share.png`) and the turn frames must be rendered with Kit
(skill `concorde-omniverse-video`, section "Clips and camera paths"). `FIELD_MOVIE_DRAFT=1` lets `probe` use the picture of v14
for layout checks only.

## Movie for a new revision

1. Bodies of the revision: render body and render nacelle (skill `concorde-bodies-and-meshes`).
2. Final scene and headline picture: `render/record_scene.py <rev> --style <style>`, then
   `bash render/queue_air_local.sh dome|stills <scene>` with the `CONCORDE_AIR_*` settings (skill `concorde-renders`).
3. `check` must give a median outline distance below about 0.3 px. If not, the camera or the picture is wrong: stop.
4. `turncam`, then the Kit turn render, then `turn`.
5. `probe`, look at the sheet, then `render` and `film`.
6. Watch the whole mp4 at full size before you call it done. Write the build into `film/README.md`.

## Splice a segment into a finished movie

Use this when the user wants new scenes but all recorded frames must stay (pattern of `film/parts_cut`):

- Make the segment as numbered PNG frames at 1920 x 1080, 30 frames/s, in the style of the movie (`movlib.py`: camera
  of the photograph, the shading, the colours).
- Start and end the segment with a cross-fade from and to the master frame at the splice point (extract those frames
  with ffmpeg `select=eq(n\,N)`).
- Encode once with one ffmpeg filter graph (`trim` of the master, `concat`), libx264 crf 14, bt709, `+faststart`.
  Do not re-encode an encoded cut.

## Rules of the movie

- Every line comes from a field evaluation or a guide of the model. A picture setting (line round, light, grade,
  schlieren look) is named as a picture setting, not as a result.
- The design scene states on the screen that no analysis ran on the shapes, and that the study ran on its base revision.
- A computed schlieren picture states the Mach number, the angle of attack, the solver, the body, the cell sizes, and
  that it is a computed picture, not a photograph.
- Chart heights at true scale, or the exaggeration on the chart. Each line and marker has a legend key.
- The 1985 photograph and the museum photographs carry their copyright note. The mp4 with the photograph is private
  material: a public showing needs a licence (`CLAUDE.md`).
- Style: near-black ground, Field Blue lines, orange zero level, Aeonik. No emojis. No em dashes.
