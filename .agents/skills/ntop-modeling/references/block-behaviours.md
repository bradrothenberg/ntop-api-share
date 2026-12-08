# Block behaviours worth knowing

Single-block behaviours that give a wrong shape or a wrong number with no error. Each was
reported from a real build on 6.3.3 and hasn't been rechecked on a later build. Probe the
result before relying on any of them.

## Lofts and sweeps

- **`loft<implicit_2d,implicit_2d>` blends the two sections' distance fields; it isn't a
  ruled surface.** The two match only when the sections are alike. With one airfoil
  section 4× the size of the other, the leading and trailing edges at mid-span lay up to
  560 mm inside the lofted body. For an exact ruled panel, `remap` one unit-chord section
  prism with x and z scaled by chord fields that are linear in span, then clip it to the
  panel slab. That matched a reference to 0.3 mm.
- **`sweep_along_two_rails` centres the profile between the rails, not on the spine**, and
  scales it uniformly by the rail-to-rail distance relative to the distance at the
  profile plane. Rails off the spine shift the section. Place the rails symmetrically
  about the spine along the profile direction.

## Fields and profiles

- **A field divisor that crosses zero draws endless sheets** in the viewport, far outside
  the body's bounding box. The CPU evaluation is fine; only the display goes wrong, and
  intersecting with a box doesn't hide it. Floor every divisor
  (`max(chord, 20 mm)`).
- **`profile_from_curves` with ends that miss by ~1e-6 mm closes the loop wrongly**, with
  no warning and `e_OK`. Profiles come out inside-out, or with false-inside wedges and wrong
  distances far from the section; snapping the ends fixed it only by chance. Build each
  section as one closed point loop in `profile_from_points`, and keep a sign probe at a
  known inside point per section.
- **`set_bounding_box` limits where a body is drawn and meshed, not the body.** A field
  that is negative outside the box still unites there and meshes inside a union's
  larger box (a slab came out across the whole assembly). Trim an unbounded field body
  with an explicit intersection before uniting it.

## Measurement blocks

- **`map_from_lists` with cubic interpolation (enum 1) overshoots in the end intervals**
  (307.5 between 272.2 and 305.6; interior intervals match Catmull-Rom), and returns 0
  outside the table. Pad one entry beyond each end and clamp the input to the table
  range.
- **`volume_integral` can return exactly 0 for a thin sliver in a large box** (a ~2 mm
  sliver in a ~1 m box at Relative Error 0.01): the sampler never lands in it. Don't use
  it alone as an interference check; probe the field at the critical points too.
- **`closest_point_on_implicit`'s `distance` is an upper bound on a non-distance field.**
  It was 1–2 % large where the foot point wasn't along the gradient, and once four orders
  of magnitude too large for a point on a symmetry plane. Keep a margin, and keep query
  points off symmetry planes.
- **`warp_cell_map` scales redistribute cells; they don't set the cell size.** The base
  cell map's cell count per axis is fixed, and a uniform scale changes nothing. For a cell
  size that varies in 2D, build the lattice as an explicit phase field (TPMS from `sin` /
  `cos` field blocks) instead of a warped cell map.
