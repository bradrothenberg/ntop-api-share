# FE meshing and verification decisions

Read before creating/refining an FE mesh or investigating slow meshing/solving.

## Separate the resolutions

| Resolution | Controls | Must preserve |
| --- | --- | --- |
| Optimization discretization | SIMP mesh, order, filter | Load paths and useful design features |
| Physical surface approximation | Tessellation tolerance, sharpening, optional remeshing | Bores, interfaces, geometry, surface topology |
| Verification FE discretization | Boundary size, volume size/growth, FE order | The response being checked |

A faithful display mesh is not automatically a good FE boundary mesh. Some volume workflows preserve small boundary triangles, so a larger interior edge target will not remove that cost. Inspect actual counts rather than trusting the target alone.

## Practical sizing sequence

1. Identify relevant feature sizes, curvature, and interfaces. Follow user/project mesher preferences. The originating workspace requires AT with sharpening and prohibits MFIB 2; these are project instructions, not universal product limitations.
2. Choose a geometry tolerance commensurate with those features. Do not carry a very tight display tolerance into every downstream mesh. The originating example's 0.25 mm AT tolerance is not a universal default.
3. Inspect closure, manifoldness, orientation, component count, and triangle count before volume meshing. Where appropriate, create a separate FE-quality boundary remesh at a useful element size while preserving interfaces; keep the faithful display mesh separately. Wire the target size into the surface remesh's `Min Edge Length` as well as `Edge Length`: otherwise curvature refinement at small bores dominates (6 mm gave ~530 k tets alone, ~72 k with both). Save before remeshing a dense AT mesh; one of ~2.7 M triangles crashed nTop.
   If the mesh's `self-intersecting` property is True (Sharpen can fold triangles at concave creases), Volume Mesh fails with "Number of intersecting triangle pairs"; use Robust Tetrahedral Mesh (`tetwild_tet_mesh<mesh,real,integer,real>[2.1.0]`) on the remesh instead.
4. Generate a modest volume mesh. Inspect its actual elements and nodes before a costly solve. Include midside nodes for quadratic elements.
5. For translational 3D solid nodes, approximately 3 times node count is a useful unconstrained-DOF estimate. Other elements, connectors, and constraints change the system. Factorization cost and memory are not linear in this estimate.
6. Solve the baseline, then decide whether refinement is necessary. Do not build the next mesh merely because a refinement control exists.

For a roughly uniform 3D mesh, halving characteristic edge length can increase element count about eightfold. This is an estimate: surface constraints, thin members, curvature, and growth can dominate.

## What the originating trial taught

An AT display surface passed directly into a volume workflow with a 1.5 mm target produced about 1.7 million elements and 2.4 million nodes. The solve succeeded, but memory approached 15 GB and the saved notebook was about 709 MB.

This was avoidable cost, not proof that such a mesh was necessary. Inspect boundary/volume counts and consider an FE-quality boundary remesh or a more selective verification model first. Do not recreate this large solve as a default test.

## Meaningful refinement and physical checks

Choose the response before refining: displacement at a parametric physical location, section resultant, strain energy, or stress away from singularities. Record units and the physical location.

Compare the same geometry, material, supports, loads, and couplings. Distinguish tessellation/interface changes from FE refinement. Use the user's accuracy requirement and observed sensitivity rather than a universal refinement count or percentage. Two similar displacement values do not establish stress convergence.

A part intended as one solid should have the intended connectivity, closed/manifold surface, and consistent orientation. Multiple components may be intentional in an assembly. Verify narrow load paths and open holes; total volume can hide either failure.

Check reaction forces and moments consistently, including remote transfer and force offsets. Verify signs and plausible deformation before interpreting small differences. A clamped bore or rigid coupling does not model bolt clearance, contact, preload, or free pin rotation automatically.

## Busy console and cancellation

Keep the last mutation and intended outputs recorded. After timeout, reconcile partial work before retrying. A liveness helper may report a closed panel while native work is busy; do not assert an unverified cause. Confirm a real test execution before further edits, and avoid multiple clients submitting commands into a busy interpreter.

Pause/resume updates was available in the observed API; active-build cancellation was not documented. A pause, timeout, or client disconnect is not evidence the current computation stopped. If a batch failed partway, repair the existing graph rather than replaying it blindly.
