# Using an ORCA implicit body as the field

The scripts need one thing from the kernel: field values at points. For an ORCA body `b` (lengths in the kernel are
metres, the drawing is in mm):

```python
import numpy as np
import orc                      # after the project's ORCA setup (ORCA_RUNTIME, ntorca_env)

MM, L = 1e-3, orc.UNITS_LENGTH


def sample(b, pts_mm):
    """Field values in mm, negative in the material, of body b at an (n, 3) array of points in mm."""
    p = np.asarray(pts_mm, float).reshape(-1, 3) * MM
    deck = orc.point(*(orc.make_deck(np.ascontiguousarray(p[:, k]), dims=L) for k in range(3)))
    v = orc.read_deck(orc.evaluate_field(orc.scalar_field_from_implicit(b), deck))
    return np.asarray(v, float).reshape(-1) / MM


part = Part(..., field=lambda p: sample(body, p), box=box_mm, ...)
```

Notes from the first project:

- This evaluates about 5 million points per second, so a part takes 20 to 250 s at 2400 pixels.
- The slope of the field was 1 almost everywhere and up to 2.25 on a sinusoidal thread. The default
  `mbd_geom.LIPSCHITZ = 2.6` covers that. A blend or a lattice can be steeper: measure it.
- For the mass, `orc.implicit_mass_props` is more exact than the grid count in `mbd_geom.volume`. Pass the result as
  `Part.mass_g` and leave `density` unset.
- ORCA prints many `[INFO]` lines. Filter them when you read a run:
  `python -X utf8 -u build.py 2>&1 | grep -v "^\[INFO\]\|different units\|COMPLEXITY"`.
- If the project has its own modules named `parts` or `mbd`, put this skill's `scripts/` folder on `sys.path` under
  the names it ships with (`mbd_define`, `mbd_geom`, `mbd_callout`, `mbd_drawing`); they do not clash.

Other kernels: anything that can give a signed value at a point works the same way (an nTop implicit sampled through
its API, a numpy function, a mesh with a signed-distance query). A plain triangle mesh without a distance query does
not; convert it first.
