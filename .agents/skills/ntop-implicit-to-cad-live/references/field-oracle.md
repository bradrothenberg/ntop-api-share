# The field oracle: nTop as the source of geometry

How to set a design, read it back, and ask the running notebook for field values fast enough to build surfaces
from them.

## Contents

1. What must be true in nTop
2. Setting a design and reading it back
3. Connecting and probing
4. Which fields to expose
5. Finding surface points
6. Sharp edges and blend rims
7. Cost, caching and working offline
8. Housekeeping

## 1. What must be true in nTop

- nTop is running with the notebook open and the Python Console panel open. If the panel is closed, the SSH login
  still succeeds and nothing executes.
- Every body you probe is a **named variable** holding an implicit body or a scalar field. A raw block that
  already feeds something else can silently lose the extra connection.
- One console session at a time. Two sessions driving the same probe blocks overwrite each other's exports.

## 2. Setting a design and reading it back

`notebook_params.set_inputs` sends one `set_block_input` per input, `wait_built` asks for the build state of the
body you will probe and requires `e_OK`.

Then read the design back instead of trusting what you sent: `export_recipe` writes the notebook as JSON, and
`variable`, `instances`, `import_by_displayname` and `input_value` pull values out of it. Read from the recipe
everything the build uses: the inputs you set, the inputs you did not set, and constants buried inside custom
blocks. Recipe values are SI: metres and radians.

Why this matters: an input may be clamped, rounded or overridden inside the notebook, an enum may not be settable
through the API at all, and a constant typed into the build is a second source of truth that goes stale. When an
input cannot be set through the API, say so and leave it out of the sweep; do not fake it.

If a property needs a real variable to be drivable (a blend radius typed as a literal, for instance), add the
variable once, connect it, and make that setup step idempotent.

## 3. Connecting and probing

```python
from oracle import connect
c, o = connect({"a": "Body A", "b": "Body B", "all": "Blended Union"}, workdir="work/probe")
f = o("all", P)              # P (..., 3) in mm -> signed field in mm, same leading shape
d = o(["a", "b", "all"], P)  # several bodies at the same points -> dict
c.close()                    # drops the connection; exit() is never sent
```

Behind it, `console_helpers.py` uses the file route of `batch_probe.py` from `ntop-notebook-api`: a CSV of points
is imported, the field is evaluated at them, and the result is exported to a CSV. The probe blocks are built once
per body; each call only changes the path of the points file and waits for the export. Exported values are in
metres and are converted to millimetres. If that skill changes its `batch_probe.py`, `b2c_init` says which names
are missing and `console_helpers.py` is the one place to adapt.

Check the first connection with a known point (a point clearly inside must be negative) before building on it.

## 4. Which fields to expose

- **Each body before the blend.** Faces away from the blend are solved on these: they are simpler, and they are
  defined beyond the place where the union cuts them off.
- **The finished body** (after booleans and blends). The blend faces are solved on it, and every gate uses it.
- With both you can measure **where a blend acts**: `fit.blend_active(min(f_a, f_b), f_all)` is true where the
  smooth union has moved the surface by more than a micrometre-scale threshold. This is how designed boundaries
  are placed (see layout-and-blends.md).

If a body is built from a formula you can write exactly (an analytic primitive, a swept conic, a spline loft with
known laws), evaluate that part in numpy instead and prove it against the oracle on a few thousand points. Exact
parts cost nothing per design and remove fit error.

## 5. Finding surface points

A surface point is a zero of the field along a line you choose. `solve.ray_root(field, O, D, lo, hi, nscan, want)`
does it for whole arrays of rays:

- `scan_bracket` samples each ray and takes the first (or last) sign change; `want=+1` asks for a crossing from
  inside to outside. Scan densely enough that a thin feature is not stepped over, and start rays from points you
  know are inside.
- `bracket_root` then converges with Chandrupatla's method (inverse quadratic interpolation with a bisection
  safeguard). It is vectorised: each iteration evaluates all rays in one oracle call. Converging to 1e-7 mm takes
  about ten iterations.

Choose rays so that they cross the surface close to its normal and only once: from a guide curve inside a
section, from an axis, along one coordinate from outside. A ray that grazes the surface is badly conditioned and
its root moves with noise.

A `SolveError` ("no sign change on n rays") is information about the model or the layout, not something to catch
and skip: look at where it happened.

## 6. Sharp edges and blend rims

- **Sharp edges.** The field has a crease along a sharp edge, and a ray aimed at the edge is ill-defined. Solve
  the two adjacent skins a small distance inside the edge (two offsets, for instance 0.02 and 0.04 mm) and
  extrapolate linearly to the edge. The same works for a flat end: solve just inside the end plane and extrapolate.
- **Measure, do not assume.** Where a feature's position follows from the inputs in principle (an edge, a flat's
  width, a section's frame), use the formula only to know where to look, and measure the actual position on the
  field. Inputs and results differ more often than expected, and the difference is worth reporting.
- **Rims where a blend ends.** A blend that ends on a rim leaves a jump in curvature there. A patch fitted across
  the rim rings; a patch that stops at the rim must meet the neighbouring surface along it. Put a face boundary on
  the rim and refine specifically along it until the gap to the neighbour is within tolerance.

## 7. Cost, caching and working offline

A round trip has a fixed cost and a small per-point cost: on the order of 100,000 points in a few seconds. So the
number of calls matters, not the number of points. Batch across faces where you can.

`fit.Cache(workdir, stamp)` keeps each stage's result on disk and deletes them when the stamp (the parameters as
read back, plus tolerances) changes. Cache the solved points, not the surfaces: with the points on disk the fit,
the faces, the solid, the file and the strict read can all be rebuilt and debugged without nTop. Only the gates
that evaluate the field need the notebook again.

Surfaces that depend on a subset of the inputs can be cached under a key made from that subset, so a sweep over
other inputs reuses them.

## 8. Housekeeping

- Probe blocks are named so that they are easy to find; remove them with `b2c_remove` when the job is done.
- If a probed body is deleted and recreated, its probe chain can stay dirty: remove the chain and let it be rebuilt.
- At the end of a sweep, set the notebook back to the design it had. Do it in a `finally`.
- Follow `ntop-beta-feedback` for anything in the API that was wrong, missing or surprising.
