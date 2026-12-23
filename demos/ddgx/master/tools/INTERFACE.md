# Notebook tools: what a model module provides

The tools in this folder turn a Python model into an nTop notebook. They work for any module in `model/` that
follows this page. A complete small example is `model/example_model.py` (copy it to start).

```
python tools/build_native.py --model <module> [--stem <name>] [--no-convert] [--only "Body" ...] [key=value ...]
python tools/organize.py <stem>
python tools/pilot.py --model <module> <tag> "<body name>" <tolerance mm> [box x0 y0 z0 x1 y1 z1] [key=value ...]
python tools/look.py --model <module> <tag> [body names ...] [key=value ...]
```

Run them from the project folder. `FIELDLAB_DEVICE=cpu` and `FIELDLAB_THREADS=6` keep the Python side off a shared
graphics card and on a few cores.

## 1. The module

| Name | Type | Meaning |
|---|---|---|
| `STEM` | str | File name of the notebook without extension, for example `'catch-tower'` |
| `TITLE` | str | Display name of the notebook |
| `DESCRIPTION` | str | A few sentences: what the model is, units, axes, and which dimensions are estimates |
| `SECTIONS` | list of `(name, description)` | The notebook's sections in notebook order. Inputs first, then one section with "Coordinates" in its name, then the build-up, then the bodies, last one with "Checks" in its name. Every section needs a plain-language description |
| `COLORS` | dict `material -> (r, g, b)` | Body colours, 0 to 1 |
| `VIEW` | dict `eye`, `target`, `half_height` | Camera when the notebook opens (metres) |
| `build(design=None)` | function | Returns the built model: an object with `parts` (list of `fieldlab.Part`) and optionally `checks` and `d`. A plain list of parts is accepted too |
| `design(**overrides)` | function, optional | Returns the design object that `build` takes. Needed only if `key=value` overrides on the command line should work |
| `RECIPE` | dict, optional | `min_shared` (default 4): an unnamed step used more than once becomes its own helper variable only if it is at least this many blocks; a larger value (20) gives far fewer helper variables and a somewhat larger recipe. `max_depth` (default 22): deepest nesting of blocks inside one variable |

The built model:

- `parts`: `fieldlab.Part(name, field, mat, section, lo, hi, show=True, h=None)`. `field` is negative inside, in
  metres. `mat` is a key of `COLORS`. `lo`, `hi` are the corners of a box that contains the body at every allowed
  input value (nTop uses it as the body's bounding box). `show=False` hides the body when the notebook opens.
  `h` is the cell size `look.py` uses for its picture.
- `checks` (optional): list of `(name, body name or field, (x, y, z))`. Each becomes a `CHECK <name>` variable in
  the last section; the value of the Python field at the same point is written to `<stem>_checks.json`.
- `d` (optional): the design object; if it has a dict `values` it is recorded with the checks.

## 2. Writing fields (`model/fieldlab.py`)

```python
import fieldlab as fl
from fieldlab import X, Y, Z, fmin, fmax
```

- Coordinates `X, Y, Z` are fields in metres. Arithmetic, `fl.sin cos tan atan2 sqrt absf exp clamp mix powf`.
- Join `fmin(a, b, ...)`, common part `fmax(a, b, ...)`, cut `fmax(a, -b)`; rounded versions `fl.smin(a, b, k)`,
  `fl.smax(a, b, k)`; `fl.shell(body, t)`, `fl.slab(coord, lo, hi)`, `fl.smoothstep(e0, e1, v)`.
- Primitives in the base frame (nTop's own blocks): `fl.sphere(c, r)`, `fl.cylinder(p, q, r)`, `fl.capsule(p, q, r)`,
  `fl.box(lo, hi)`, `fl.torus(c, axis, R, r)`.
- Shapes in any coordinates `p = (x, y, z)` (use these for moved or repeated parts): `fl.rod(p, a, b, r)`,
  `fl.can(p, (cx, cy), r, z0, z1)`, `fl.ring(p, R, r, z)`, `fl.brick(p, centre, half_sizes)`.
- Patterns: `fl.wrap(u)` is `u - round(u)`: evaluate ONE feature in a wrapped coordinate and it repeats.
  `fl.hexagon`, `fl.hex_tiles`. Moving parts: `fl.rotate2(a, b, angle)` gives the turned coordinates.
- Curves: `fl.spline2d(control_points, u, v)` is nTop's Spline DF (signed distance to a 2D B-spline; a revolved
  profile is `spline2d(cps, radius, Z)`), `fl.Guide(name, u0, u1, values)` a smooth function of one coordinate.
- **Inputs**: `fl.param('Name [unit]', value, 'NN Inputs section', 'One line that says what it does.')`.
  It is a constant in Python and a real variable in nTop. Everything computed from it stays live in the notebook.
  The one-line descriptions are appended to the description of the input's section automatically.
  A value used through plain Python (`int(...)`, `math.cos(...)`, a loop count) is frozen when the notebook is
  written; say so in the description if it matters.
- **Names are the notebook**: `field.named('Plain words [unit]', 'NN Section')` makes a variable with that name in
  that section. Unnamed shared or deep steps become automatic variables called `Owner | Max 3`. Name every step a
  reader should follow, and keep the automatic ones few.
  Two formulas that are identical are ONE variable, even when two different parts wrote them; naming it a second
  time renames it for both (build_native prints a note when that happens, so the surviving name can be made to fit).
  A named `fmin`/`fmax` stays one step when it is used inside a larger `fmin`/`fmax`; an unnamed one is merged into it.
  `fl.rod(p, a, b, r, 'Name of the position along the bar (0 to 1)', section)` names the one step a bar uses three times.

## 3. Readability rules (the display pass enforces what it can)

- First sections are the inputs, before the coordinates. Inputs carry their unit in the name.
- Sections are ordered top-down; no block uses a variable defined below it
  (`variables_used_before_they_are_defined` in `<stem>_presentation.json` must be empty).
- Every section has a description; every block and section is collapsed.
- Finished bodies sit in one section near the end, coloured; the checks section is last.

## 4. What the tools write

| File | Written by | Contents |
|---|---|---|
| `native/notebook/<stem>.json` | build_native | The recipe: every block |
| `native/notebook/<stem>_layout.json` | build_native | Section of each variable, section order and descriptions, inputs, colours, camera |
| `native/notebook/<stem>_manifest.json`, `_checks.json` | build_native | Counts and block types; check points with the Python values |
| `native/notebook/converted/<stem>.ntop` | build_native | Raw `ntopcl convert` output |
| `native/notebook/<stem>_convert.json` | build_native | ntopcl exit code and seconds |
| `native/notebook/<stem>.ntop` | organize | The notebook to open |
| `native/notebook/<stem>_presentation.json` | organize | Section counts, `computation_unchanged`, hashes |
| `native/pilot/<stem>_<tag>_verify.json` | pilot | nTop's mesh of one body against the Python field |
| `preview/notebook/<stem>/<tag>.png` | look | Picture of the bodies from the Python field |

## 5. nTop

`tools/ntop_env.py` holds the one machine setting (where `ntopcl.exe` is; environment variable `NTOPCL`) and runs
every ntopcl job under the lock `.local/locks/ntopcl.lock`, so only one runs at a time. Set `NTOP_JOB_OWNER` to
your name so the lock says who holds it. `ntopcl convert` builds the notebook and runs it: a recipe that only
defines implicit bodies converts in seconds to minutes, a recipe with a mesh block takes as long as the mesh.
A notebook stores the meshes it computed, so pilot notebooks are large and are deleted after the comparison;
the published notebook holds no mesh block.

## 6. Fixed bodies (optional)

A model module may name finished implicit bodies that are stored in the notebook as they are:

```python
FIXED = dict(folder='fixed', section='41 Fixed detail bodies', bodies=[
    ('rudders.implicit', 'Rudders', 'red', True),            # file in the folder, body name, key of COLORS, shown
])
```

`build_native.py` adds one Import Implicit Body block per file to the recipe, converts, and then
`tools/fixed_bodies.py` stores the data of each file inside the notebook in place of the import block, so the
notebook needs no file beside it. The files are in metres on the axes of the model. These bodies do not follow the
inputs. `FIXED['cut']` (optional) lists formula bodies from which fixed bodies are subtracted:
`(new body name, formula body name, [files], key of COLORS, section)`; that section must come after the fixed
bodies' section. `python tools/fixed_check.py --model <module> <tolerance mm>` has nTop mesh every fixed body and
compares the bounds of each mesh with the box recorded in `<folder>/groups.json`.
`python tools/inputs_doc.py <stem>` writes `docs/inputs.md` from the layout file.
