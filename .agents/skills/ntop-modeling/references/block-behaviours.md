# Block behaviours worth knowing

Single-block behaviours that give a wrong shape or a wrong number with no error. Look a
block up here the first time you use it. Each entry names the build it was seen on (6.3.3
where none is given) and hasn't been rechecked since; probe the result before relying on it.

## Booleans, lines and planes

- **Blend radius 0 isn't Sharp.** A boolean's Blend Type defaults to Rounded
  (enum 0). At radius 0 its surface is right, but its field isn't a distance (6.5.3):
  - **Union:** where both bodies overlap it reads `-sqrt(a² + b²)`, not `min(a, b)`
    (−4.24 where a sharp union reads −3).
  - **Intersect:** beside faces that coincide it reads about √2 × the distance
    outside (1.414 where a sharp one reads 1.0).

  Anything that later reads field values inherits the error: an offset or shell (a
  thinner wall), a downstream blend, a probe of a thickness. For exact `min`/`max`,
  set Blend Type to Sharp (enum 2) through one recipe-seeded `core.var<blend_enum>`
  shared by every sharp boolean (see `ntop-notebook-api`'s recipe enum fallback in
  [verification and recipe import](../../ntop-notebook-api/references/verification-and-recipe-import.md)).
- **Large blends grow convex outlines away from the seam:** a 14 mm blend grew an r16
  boss by 3–4 mm (6.4.2). Keep blends small where the outline matters, and probe it.
- **Chamfer fallback, when the Chamfered blend type can't do it** (the edge isn't formed
  by a boolean you control, or the chamfer needs a different angle or unequal setbacks;
  the Chamfered blend's angle can't be changed): subtract exact sharp geometry, an
  infinite half-space per flat edge or a cone for a circular edge, positioned through the
  two points the true chamfer touches. A boolean's list-typed Bodies-style input accepts
  a single `implicit`-typed *property* (a plane's or cone's `body`) through a direct
  `connect_block_property()`, no list-append needed; `append_to_list()` itself generally
  can't take a property, only a block's own output.
- **`two_point_line`'s `direction` and `start tangent` point from Point 2 to Point 1**
  (6.3.3 to 6.5.3). Only `end tangent` points from Point 1 to Point 2. For the
  start-to-end direction, use `end tangent`, or subtract `start point` from `end point`.
- **A `plane_from_normal` body is the half-space behind its normal.** Its field is the
  signed distance along the normal: +1 at 1 mm in front, −1 at 1 mm behind (6.5.3).
  So subtracting it keeps the side the normal points to, and intersecting with it
  keeps the side behind. Point the normal accordingly, or use the `inverted` property.
- **Extrude Profile's defaults:** Symmetric is off, so it extrudes the full distance in
  one direction from the profile plane, and Direction defaults to the profile's normal.
  Confirm a default from the block's docs before working around it.
- **A bounding box reading can be wrong once a polar-array body is part of a union.**
  If a reported box reaches past the union of the bodies' own boxes, which a correct
  union box can't, probe the field at the predicted true face instead.

## Bodies consumed together

- **Voxel-based consumers (nTop Fluids / LBM) need ends staggered by at least 2 cells:**
  voxelization inflated bodies by about 1–1.5 cells (seen on a pre-6.3 build). For an
  inlet or outlet, let the fluid stick out past the solid and make the
  boundary-selection body cover the protruding end.
- **`Meshing failed: Fluid domain N is not watertight`** (N 0-based over the Virtual
  Model's Domains list, pre-6.3 build) usually means a coincident face between domains,
  not a leak in the fluid. Check shared end faces (ports, flanges, caps) first, with the
  coincident-face check in SKILL.md's "Verifying geometry".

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
