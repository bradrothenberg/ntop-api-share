# Face layout, and blends as faces

How to get the same faces in the same place for every design, and how to turn a smooth blend between two bodies
into faces that close with their neighbours.

## Contents

1. The layout is designed, not discovered
2. Finding where a blend acts
3. A blend zone with designed boundaries
4. Ribs: the rows of a blend patch
5. Classes and vertices
6. Ribs that cross
7. When a design does not fit
8. Checklist for a new layout

## 1. The layout is designed, not discovered

Write the layout down as a list before building: face names, what surface each lies on, what bounds it on each
side, which faces it meets. Names should say the region and the side (`SKIN_UPPER_INNER`, not `face17`), and the
list is the same for every design. Group names into a few layers by function.

Good boundaries are, in this order: lines the model itself declares (a symmetry plane, an end plane, a station
where a law changes, a sharp edge), parameter lines of an exact surface, and curves you design. Bad boundaries are
anything read off the result: the outline where a blend "ends", a level set of curvature, the edge of a mesh
region. They move irregularly with the parameters, and sooner or later they change topology.

## 2. Finding where a blend acts

With the fields of the bodies before the blend and the field of the finished body:

```python
act = fit.blend_active(np.minimum(f_a, f_b), f_all)      # True where the surface was moved
```

On a single body's skin (where `f_a` is zero) this reduces to comparing the other body's field with the blended
one. Scan the skins coarsely for activity, then bisect for its extent (`fit.bisect_onset`, one oracle call per
iteration for all scan lines). Two results matter:

- the last station along each body where the blend still changes that body, which places the **rim** of the
  blend zone on that body, a margin further out;
- the range of activity on the other body, which places the **designed curves** there, again with a margin.

Make the margin a rule of the inputs (a few percent of the blend radius, with a floor), not a number.

Check at once that the activity ends before the next feature of the layout (the next station, an end cap,
another blend). If it does not, the design is outside the layout: raise `LayoutError` saying which feature the
blend reaches.

## 3. A blend zone with designed boundaries

The blend zone is the region whose faces are solved on the blended field. Bound it by:

- a **rim** on the smaller body: one of its own sections, just outside all activity, so the neighbouring skin face
  ends on a parameter line;
- **designed curves** on the larger body: smooth, simple curves in that body's own surface coordinates (for
  instance parabolas tangent to a station line at their apex), placed beyond all activity;
- **model lines** such as the symmetry plane, where the zone reaches them.

Inside the zone the patches cover blend and non-blend surface alike. Where the blend is not active they just
reproduce the underlying body, within the fit tolerance. The cost is a few more solved points; the gain is that the
outline of the zone is yours and its topology cannot change.

After the patches are built, evaluate the activity on the designed curves once more. Any activity there means the
zone is too small for this design.

## 4. Ribs: the rows of a blend patch

A blend patch is a grid whose rows ("ribs") run from the rim, across the blend, to the far boundary.

- Make every rib **planar**: the plane spanned by a fixed direction of the smaller body (its axis, pointing at the
  larger body) and a direction normal to the rim at the rib's start. Planar ribs make the far end computable.
- The **far end** of a rib is where its plane's trace on the larger body leaves the zone. If the larger body is
  exact, this is numpy geometry with no oracle call: follow the trace and bisect on the zone function.
- **Points on a rib**: for points spaced along the chord from start to far end, take the nearest zero of the
  blended field along the in-plane normal of the chord. Cluster the points toward both ends.
- Around an end of the rim that is a flat or an edge rather than a smooth turn, **fan** the ribs: start points
  move along the flat while the direction turns from one corner's normal to the other's, with the first and last
  fan rib exactly equal to the corner ribs, so neighbouring patches share those ribs as seams.
- Where a far end lands in a symmetry plane and the blend has lifted the surface off the larger body there, move
  the far point out along the plane's line to the blended surface.

Fill ribs until the far points are evenly spread, then let `fit.refine`-style refinement add ribs and points where
the fit is off.

## 5. Classes and vertices

Going round the rim, ribs differ in **where they end**: on designed curve 1, on designed curve 2, in the symmetry
plane on one side or the other. Call that the rib's class. A patch is a run of ribs of one class, so that its far
edge lies on one boundary.

- Find the rib parameter where the class changes by bisection (pure geometry, to 1e-13 in the parameter). That
  rib is a seam between two patches and a vertex of the layout.
- Check the sequence of classes round the rim against the layout. A missing or extra class change is a
  `LayoutError`; say which and where.
- A designed curve that crosses a line of the larger body's own layout (the line between two of its faces) gives
  another vertex: bisect for it, add that rib to the grid, and put its far point **exactly** on the line.
- Vertices that depend on parameters may move from one feature to another (from the rim proper onto the fan at an
  end, say). Decide the patch list so that both cases give the same faces, and record which case occurred.

## 6. Ribs that cross

Ribs leave the rim along its normal. If the rim surface has even a slight concave dip, the normal swings back
there: a milliradian over a rib a metre long moves the far end by a millimetre, which can be more than the spacing
of the ribs at the rim. Later ribs then end behind earlier ones, and a surface through all of them overlaps itself
in a thin sliver. The sliver lies on the true surface, so the fit error is fine and the distance gates pass. It
shows up as an invalid or self-intersecting edge in a strict read, in some designs and not in others.

Three measures, all in `brep.py`, and all needed:

- `thin_ribs(G, forced)`: walking along the rim, keep a rib only if every one of its points lies ahead of the last
  kept rib, measured across the ribs. Ribs that must stay (seams, vertices) go in `forced`; ribs before them are
  dropped instead. The patch then spans the dip in one step.
- `rib_surf(G, pu, pv, name, E)`: the usual cubic across the ribs wherever it moves forward; where it would run
  backwards (rows that advance unevenly make a C2 cubic overshoot), tangents are replaced and shortened, at the
  price of C1 instead of C2 at those ribs.
- `fold_count(S, pu, pv)` must return `(0, 0)`: no sample runs backwards across the ribs, the normal never flips.
  Anything else stops the build.

Record per patch how many ribs were left out and the widest step on the rim this caused: it is a real, small
simplification of the geometry and belongs in the report. Intervals that span dropped ribs cannot be refined
further (a new rib there would cross again), so exclude them from the refinement decision and report their error
separately.

## 7. When a design does not fit

Raise `LayoutError` with a sentence a user can act on: which feature, where, by how much. Typical causes: a blend
that reaches the next station or an end cap; a body positioned so that the rim no longer projects onto the other
body where the layout assumes; a designed curve that crosses a layout line twice; a feature that vanishes (a flat
whose width goes to zero).

Then there are three honest options, and the user chooses: narrow the parameter range, enlarge the zone rule, or
define a second layout for that family of designs (with its own face list). Do not let the build pick a different
topology by itself.

## 8. Checklist for a new layout

- The face list is written down, with names, neighbours and layers.
- Every boundary is a model line, a parameter line of an exact surface, or a designed curve with a margin rule.
- Every vertex is found by bisection and placed exactly; none is a typed number.
- The build fails loudly on each way the layout can break, and each failure message was seen at least once by
  deliberately pushing a parameter too far.
- Two designs at opposite ends of the range have been built before any tuning at nominal.
