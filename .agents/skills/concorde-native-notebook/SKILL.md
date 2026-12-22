---
name: concorde-native-notebook
description: How the Python field graph of the Concorde model becomes a native nTop notebook (.ntop) of a revision, how the notebook is verified against the Python model, organised into readable sections, and how pictures of the geometry are made with nTop without the user interface. Use this whenever the user asks for a notebook of a revision, wants to open the model in nTop, asks for nTop screenshots or views, or when a change of the model must reach the notebook builder.
metadata:
  release: external
---

# nTop notebooks of the model

The Python field graph in `model/concorde.py` is the source of truth. The tools write it as an nTop recipe, convert the
recipe with `ntopcl convert`, and organise the notebook. Nobody edits a computation block by hand. To change the
geometry, change the model or its tables and build again. Full record: `native/README.md`.

Use the installed nTop 6.3.3 (`C:\Program Files\nTopology\nTopology\ntopcl.exe`; set `NTOPCL` for another path). The
general skill `ntop-automate` describes `ntopcl`.

## Build a notebook of a revision

```
CONCORDE_TABLES=tables_v14.json        FIELDLAB_DEVICE=cpu uv run python tools/build_native.py --set full --stem concorde_v14
CONCORDE_TABLES=tables_v14_flight.json FIELDLAB_DEVICE=cpu uv run python tools/build_native.py --set full --stem concorde_v14_flight
uv run python tools/verify_native.py checks concorde_v14
uv run python tools/verify_native.py params concorde_v14
uv run python tools/verify_native.py resave concorde_v14
```

- `build_native.py` prints the block and variable counts, writes the recipe, converts it and organises the notebook
  (`native/notebook/<stem>.ntop`). `--no-convert` stops after the recipe. `tools/convert_recipes.py <stem>` and
  `tools/organize_notebook.py <stem>` run the later steps alone; `organize_notebook.py --dry-run <stem>` prints the
  section plan.
- A conversion takes 10 to 30 minutes. Run one nTop process at a time.
- An exit code of -1 with "Logout failed" after the notebook is written is the licence logout of nTop. The tools check
  the file: the notebook is complete when the headless run of the organised notebook agrees at all check points.
- Sets: `full` (all eight bodies), `wbf` (the flow body), `wing`.

## Verification

| Test | Command | Passes when |
|---|---|---|
| Check points | `verify_native.py checks <stem>` | The native field agrees with the Python model at each point (about 1e-7 m for the revision notebooks) |
| Edited parameters | `verify_native.py params <stem>` | An edit of a live variable in the notebook gives the value of the Python model with the same edit |
| Load and save | `verify_native.py resave <stem>` | nTop loads and saves the organised notebook with the same blocks, variables and sections |
| Native mesh | `verify_native.py mesh "Concorde wing body fin" --tolerance 0.02 --timeout 2400` | nTop meshes the body |

Records go to `native/reports/<stem>_*.json`. State the number of check points and the largest difference with each
notebook.

## Deliver a readable notebook

- Sections in a logical order: parameters, guides, each part, blends, bodies. The organise step stops if a variable has
  no section or is used before it is defined.
- Deliver it collapsed, with the body of interest shown ("Concorde with nacelles").
- Each body is an implicit with a bounding box and a colour. The boxes are fixed numbers: a large parameter change can
  need a larger box.
- Fields use abs(Y), so one body covers both sides.

## When the model gets a new field or table

`tools/native_bodies.py` has its own copy of some parts (fin, nacelle shell). A new table or intermediate field of the
model must be added there, with a section rule in `tools/organize_notebook.py`. Until that is done, say that the
notebook builder does not have the change (for example: no elevon kink, no nacelle wall form, not checked with 15
chord control values). Check that the layout, manifest and check files of older table files are byte-equal before and
after such a change.

## Pictures of the geometry from nTop

nTop 6.3.3 draws a notebook without a window and writes one PNG for each camera with a transparent background:

```
ntop.exe --screenshot <folder> --renderTestConfig <test_config.json> <notebook.ntop>
```

`ntopcl` accepts the two options but writes no picture. With `isPersp` false and the keys `left`, `right`, `bottom`,
`top` in the camera file the view is orthographic. The tools wrap this:

```
uv run --with fast-simplification python tools/ntop_exterior.py meshes --scene geom_v13 --light
uv run python tools/ntop_exterior.py notebook --scene geom_v13 --stem concorde_v13_exterior --light
uv run python tools/ntop_exterior.py shoot --stem concorde_v13_exterior --only plan_ls,side_ls
uv run --with matplotlib --with pillow python tools/ntop_annotate.py --only param_forebody --report
```

Each camera is stored with its eye, axes and metres for each pixel (`cameras.json`), so that model curves can be drawn
on a picture at the right place. State the projection of each picture (orthographic or perspective) in its caption.

Screen captures of the whole nTop window: `tools/ntop_capture.py`, `tools/ntop_views.py` (`native/README.md`, section
"Screen captures of nTop").

## What to say with a notebook

- Which table file and which revision it holds, ground shape or flight shape.
- The check result, and what was not checked.
- That a revision without a notebook has none. Do not point the user to a notebook of another revision as if it were
  the same geometry.
