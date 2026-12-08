---
name: concorde-implicit-model
description: How the parametric Concorde model is built as nTop implicit fields in Python (wing as thickness over a B-spline camber surface, fuselage sections, fin, nacelles, junction blends, edge beads), how tables and guides drive it, and how to evaluate, preview and check it. Use this whenever a task reads or changes model/concorde.py, model/nacelle.py, a table in model/data, a guide curve, or asks "how is this part defined", "add a parameter", "why does the surface do this", or wants to build another aircraft with the same method.
metadata:
  release: external
---

# The implicit model

## Idea

One Python field graph is the source of truth. Each shape is a scalar field in metres that is negative inside. The
same graph has two back ends (`model/fieldlab.py`):

1. Evaluation with torch (GPU, or processor with `FIELDLAB_DEVICE=cpu`) for meshes, distances and checks.
2. An nTop recipe of native blocks for the notebooks (skill `concorde-native-notebook`).

Because both come from one graph, a notebook and a Python evaluation agree to about 1e-7 m. Nobody edits a notebook
block by hand: change the model or its tables and build again.

## Data flow

```
sources -> tables (model/data/tables*.json, each with its source text) -> guides (fieldlab.Guide, shapes.G)
        -> part fields (wing, fuselage, fin, nacelle) -> blends -> aircraft(config)
```

- `model/refdata.py` loads one table file. The environment variable `CONCORDE_TABLES` selects it
  (`tables_v14_flight.json`). All table names become attributes (`R.CAMBER_C`).
- A table is a list of stations and values. A guide is a clamped uniform cubic B-spline through them. The guide is the
  curve that the model and the notebook both evaluate, so check fairness on the guide, not on the table.
- `model/concorde.py` holds the construction only. Numbers belong in the tables, with a source or the word ASSUMED.
- An optional table keeps old revisions unchanged: when a table is absent, the code builds the graph of before
  (`THICK_D`, `FIN_FORM`, `NAC_WALL_FORM`, `ELEVON_NEUTRAL_DEG`).

## Parts

| Part | Construction | Main tables |
|---|---|---|
| Wing | Planform guides x_le(y), x_te(y). Thickness ratio guide. Unit thickness form on the chord fraction u, with a correction along the span. Camber surface z_c(u, y). One analytic field `(v^2 - P) / (abs(v) + sqrt(P) + eps)`, with v the height above the camber surface and P the squared half thickness: the zero level is the defined surface and no boolean of two skins is necessary | `LE_X`, `TE_X`, `TC_VAL`, `CAMBER_C`, `CAMBER_NC`, `THICK_Y`, `THICK_D` |
| Camber surface | Tensor B-spline: control heights along the chord on sqrt(u), each a guide along the span. The square root puts the control at the leading edge, where the droop is | `CAMBER_Y`, `CAMBER_C` |
| Fuselage | Each half of a section is a half superellipse about the widest waterline: half width, crown, keel, upper and lower exponent as guides along X. Flat flight-deck flank, flat visor panes inside a smooth mask, probe, strake | `FUS_HALF_WIDTH`, `FUS_ZM`, `FUS_PU`, `FUS_PL`, `FUS_BOTTOM`, `FLANK_PLANE`, `CANOPY_PANES` |
| Fin | Thin symmetric section, planform guided along Z, thickness form along the height | `FIN_XLE`, `FIN_XTE`, `FIN_FORM`, `FIN_BLEND` |
| Nacelles | Local frame at the upper lip (xi aft, eta outboard, zeta down from the roof plane): lip plate, diverter, side walls, splitter, ramps, throat, cowl, diffuser, ducts (`model/nacelle.py`). The roof plane hangs on the wing lower surface at the lip point | `NAC_*` |
| Junction | Smooth union of wing and fuselage with a blend width that changes along X and falls to about 0.05 m at the wing apex and at the root trailing edge | `JUNCTION_X`, `JUNCTION_UPPER`, `JUNCTION_LOWER` |
| Edges | Every thin edge ends in a bead (`EDGE_BEAD_R`, at least 1/8 inch); tips end in a full round (`TIP_ROUND`) | |

Configurations of `concorde.aircraft(config)`: `w`, `wb`, `wbf` (wing, body, fin: the CFD body), `wbfn` (with nacelles).

Switches: `CONCORDE_ELEVON_DEG` (all elevons together, a kink of the camber surface at the hinge line; zero leaves the
graph unchanged), `CONCORDE_NOZZLE=scan` and `CONCORDE_WINDSCREEN=scan` (picture detail and approach bodies).

## Rules of construction

- A join is smooth: a smooth minimum or maximum, or a mask with continuous curvature (`body + mask (panes - body)`).
  Do not join two fields that are equal over an area with a smooth operator: the result is an offset.
- A flat panel or a straight edge of the aircraft is a straight line in its guide.
- The width of a round between a flat and the skin is a quantity of the scan. Fit it; do not take a default.
- A control deflection is a camber change with a span mask. The thickness field needs no change.
- A thin surface does not end in a flat cut and not in a knife edge.
- The model is symmetric: fields use abs(Y).

## Evaluate and look

```
uv sync
uv run python tools/check_model.py                 # dimensions, areas, nacelle numbers against the sources
uv run python tools/check_area.py                  # Mach 2 area distribution
CONCORDE_TABLES=tables_v14.json uv run python tools/look.py --config wbfn --h 0.04 --shots iso under front top --tag v14
uv run python tools/look_nacelle.py
CONCORDE_TABLES=tables_v14.json uv run python tools/look_forebody.py --tag v14 --zebra
```

The evaluator needs a CUDA GPU (torch 2.6, CUDA 12.4 build) or `FIELDLAB_DEVICE=cpu`.

For a distance of points to the model use the field with its exact gradient (first-order signed distance, as
`tools/scan/scanlib.py` does). The helper `concorde.half_thickness_np` is about 2.3 percent too thin for tables with
`TIP_ROUND` (v10 and later); the field is right. Do not correct the helper without a decision of the user: the nacelle
height depends on it.

## When the model code must change

Prefer a table change. A change of `model/concorde.py`, `foil.py`, `fieldlab.py` or `shapes.py` gives a new model
hash (`cfd/common.py`, `model_hash`), and each body with the old hash must be exported again before
`render/prep.py`, `render/fine_patch.py` or `tools/ntop_mesh.py` accept it.

When code must change:

1. Make the new behaviour depend on a new optional table, so that old table files build the old graph.
2. Run `uv run python tools/check_revisions.py`. Every older table file must give bit-identical fields. The record
   is `native/reports/revisions_unchanged.json`.
3. Add the new intermediate field to `tools/native_bodies.py` and a section rule to `tools/organize_notebook.py`, or
   say that the notebook builder does not have the change.
4. Check `mdao/shape.py` and the design study rules, or say that they do not know the new table.

## To build another aircraft with this method

1. Collect the sources and write a digest of each one (`reference/`). Record the source text with every table.
2. Start from drawings and public data (revision v1), check against every independent source, and only then tune to
   a scan.
3. Choose a parameterization that follows how the aircraft was lofted: guides along the body axis and along the span,
   few numbers, straight where the aircraft is straight.
4. Keep one field graph as the source of truth and generate everything else from it.
5. Give each cache and each exported body a hash of the tables and the model files.

More detail: `README.md` sections 2 to 5, `LESSONS.md` sections "Sources" and "Modelling".
