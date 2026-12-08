---
name: f1-car-modeling
description: Build and revise detailed F1-style cars in nTop, using measured reference geometry, native implicit construction, shape comparisons, and verified native-body render exports. Use for car geometry and its engineering visualization, not unrelated vehicle maintenance or race predictions.
metadata:
  release: external
---

# F1 car modeling

Establish which geometry is being authored, which is measured reference data, and which is rendered. Keep those identities traceable through the notebook, exported mesh, USD scene and images.

## Choose the construction route

Use the user's stated route. An independent concept uses authored guides, section lofts and analytic native features. A reference-derived reconstruction uses reference mesh/CAD data to construct native bodies and editable modifiers. Explain that mesh-to-implicit reconstruction does not recover the original CAD feature history. Do not silently substitute a downloaded mesh when independent modeling was requested. Existing authorization to use reference-derived bodies persists; do not ask for it repeatedly.

For matching work, choose a primary reference and identify secondary cross-checks. Normalize units, wheel centers, wheelbase, track width and coordinate handedness once. Apply scene-node transforms before comparing geometry. Keep one fixed alignment for all views; do not independently stretch or translate each silhouette to improve a score.

## Model the car as connected systems

Separate body panels, halo, front/rear wing elements, endplates, floor/diffuser, suspension, wheels/brakes and cockpit hardware. Check halo planform, swept side profile, frontal opening, member cross-sections and all three chassis attachments. Check wing slots, thickness, endplate curvature, supports and gaps. Match the reference proportions before adding decals and cosmetic details.

For native section lofts, use enough control to reproduce measured shape while avoiding oscillation. A smooth spline is not automatically a fair surface. Inspect curvature/reflection lines, grazing light and sections; protect intentional creases and panel gaps. Do not hide poor geometry with smooth shading.

Before mesh-derived reconstruction, inspect open boundaries, duplicate surfaces, normals and nonmanifold edges by component. An open skin patch is not a closed radial section. Convex hulls can erase undercuts; high-order Fourier fits can add ripples. Close intended solid interfaces or construct appropriate panel volume, preserving openings. A uniform inward skin can fail around complex seams and can disappear in a coarse native viewport. Treat those symptoms as unresolved defects, not successful native conversion.

Read [native construction and inspection](references/native-workflow.md) when authoring or exporting in nTop. Use available local API documentation to inspect exact block identifiers and input signatures rather than inventing them.

## Verify geometry before rendering it

Measure both overall silhouettes and important components. Use plan, side, front and rear at fixed scale, plus oblique/grazing-light inspection and attachment checks. Whole-car overlap can conceal a wrong halo or wing. Front and rear orthographic silhouettes have the same occupied projection and do not independently establish depth or visible-part correctness.

`scripts/compare_silhouettes.py` computes fixed-coordinate occupied-area intersection-over-union and writes difference overlays. Inputs must already share coordinates/units, or use explicitly supplied transforms/scales. It does not prove surface fairness, topology, connectivity or physical validity. Use the user's threshold when given; otherwise report actual measurements and limitations. Never turn a halo-only score into a whole-car claim.

Keep native build state, source topology, native export geometry, simplified display geometry and final image validation separate. A successful block state or valid file header proves only its own stage. Preserve failed attempts and avoid promoting them into acceptance evidence.

When the user requests native bodies in renders, construct the car scene exclusively from actual nTop exports with hashes and source-recipe receipts. Require every visible car component; no reference fallback or mixed unlabelled proxy parts. Native viewport captures must show the actual notebook geometry, not a fabricated application interface. Use reference meshes only in labeled comparison views.

## Dynamics and film

Read [simulation and presentation](references/dynamics-and-film.md) when connecting geometry to telemetry or a movie. Styling does not itself establish aerodynamic improvement. Keep measured, assumed, solved and artistic quantities distinct. Respect any existing design/storyboard approval gate before full-film rendering; a prior revision's approval is not a new design approval.

Save project-relative sources, explicit units, exact tool versions where measured, asset hashes and runnable build commands. Keep executable/runtime locations configurable. Preserve upstream licensing/provenance and avoid bundling credentials or proprietary tool installations into a source repository.
