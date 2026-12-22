---
name: ntop-meshing
description: Choose, size, check, and export surface meshes (triangle meshes) from nTop bodies through the Notebook API — Mesh from Implicit by AT / Body / DC, Mesh from CAD Body, simplify and remesh, triangle-count and file-size budgeting, watertightness checks, and STL/OBJ/PLY/3MF export — plus meshes made only for visualization. Use when a body must become a mesh for export, printing, sharing, or display. Not for FE/volume meshes for solvers.
metadata:
  release: external
  audience: public
---

# Surface meshing for export and visualization

> **Required first step:** before doing anything else, load `ntop-beta-feedback` (Skill tool, or read `../ntop-beta-feedback/SKILL.md` if you read skills as files) and follow it for the whole task. Do not skip it, and do not start on the task first.

Console mechanics (connecting, block discovery, wiring, units, `add_variable`, build state) belong to [ntop-notebook-api](../ntop-notebook-api/SKILL.md); load it first. This skill is the meshing judgment layered on top. FE and volume meshes for solvers are out of scope.

Block names and defaults below come from nTop's published documentation. **Discover live block ids, input names, and enum labels on the running build** (input names can carry quirks, e.g. AT's input was literally `Tolerance ` with a trailing space).

## 1. Decide the purpose first

The purpose sets tolerance, triangle budget, and checks. Settle it before picking a block.

| Purpose | Needs | Does not need |
| --- | --- | --- |
| Manufacturing / printing export | Watertight, manifold, no self-intersections; tolerance below the process resolution; sharp features kept | Uniform triangles |
| Visualization / screenshots | Looks right at the viewing scale; fast to build | Watertightness, tight tolerance |
| Measurement or clearance checks | Coarse but correct | Fine tolerance (a fine mesh can take minutes) |

State the purpose, units, and target file size in your plan. If the conclusion only needs a coarse mesh, mesh coarsely.

If the destination needs real CAD faces (STEP), that capability doesn't exist yet. Look into Convergent Bodies.

## 2. Choose the meshing block

| Starting point | Block | Use when | Watch for |
| --- | --- | --- | --- |
| Implicit body | **Mesh from Implicit by AT** (Adaptive Tessellation), **default overload** | **The default choice.** Big faces on flat regions, small where fidelity is needed, so a lower triangle count | Inputs: Body, Tolerance, Max Edge Length, Sharpen, Remesh. **Sharpen** keeps sharp features but slows the build, so enable it only when needed. **Remesh** when uniform triangles and a controlled triangle count matter; without it triangles are irregular. Tolerance can be a **field**, for spatially varying fidelity. Use the second overload only for advanced cases |
| Implicit body | **Mesh from Implicit Body** (voxel based) | Works, but not generally recommended | Tolerance sets voxel size (half the tolerance); unsimplified triangles roughly **quadruple each time tolerance halves**. Tolerance alone gives watertight, manifold output. Min feature size removes smaller features and holes; Simplify forcibly decimates ~90% |
| Implicit body | **Mesh from Implicit by DC** (dual contouring) | Works, but not generally recommended | May self-intersect or be non-manifold; usually needs refinement. Feature size must be smaller than the smallest feature to keep |
| CAD body | **Mesh from CAD Body** | Source is B-rep | Mesh is an approximation; faces are not CAD faces |
| Voxel grid | **Mesh from Voxel Grid** | Source is a grid | |

**Never use Mesh from Implicit Body 2** (beta). Pick AT instead.

Default recommendation: AT, default overload, tolerance matched to the purpose (see section 3), with Max Edge Length set so it cannot produce huge flat triangles. Move to another block only if AT cannot meet the purpose.

## 3. Budget before building

Do this before the first full-resolution build.

- **Tolerance:** rule of thumb, **start at about 1% of the bounding box** size, then tighten only if the purpose needs it. Check against the smallest feature that matters and the process resolution. Do not carry a very tight display tolerance into every output.
- **The bounding box must be finite.** An unbounded body (for example an infinite field or 2D body) has no usable bbox, so tolerance sizing and meshing fail or explode. Intersect it with a finite bounding body first.
- **Estimate cost:** halving tolerance can quadruple the triangle count (voxel block), and build time and memory grow with it. Step down gradually from a coarse tolerance rather than starting fine.
- **Check actual counts** (triangles, vertices) and estimated file size after the first build. Binary STL is about 50 bytes per triangle; ASCII STL and OBJ/PLY are larger. 3MF is typically about one third the size of STL for equivalent geometry.
- **Large first meshes:** an AT mesh of 2.7M triangles passed into Remesh Surface crashed nTop with a stack overflow (observed). Turn on AT's own Remesh with a Max Edge Length to keep the count down instead of remeshing a huge mesh afterwards.
- **On timeout, stop submitting mutations and reconcile** (see ntop-notebook-api). A client timeout does not cancel native meshing.

## 4. Check the mesh

Choose the checks the purpose needs. Mesh properties available include `closed`, `edge manifold`, `vertex manifold`, `oriented`, `self-intersecting`, and counts. Properties without a direct getter can be exposed through a small wrapped computation (integer plus zero for counts, boolean XOR false for flags). Some topology checks are expensive, so run only the ones that matter.

**Do not rely on numbers for intersections and similar defects.** nTop gives no quantitative measure of self-intersections and the like, only warnings and flags. Report what the warning or flag says; do not invent or infer counts or severities from it.

- **Printing/manufacturing:** closed, manifold, oriented, not self-intersecting, expected component count (*Split Mesh* gives components).
- **Exchange:** triangle count, bounding box, and volume within tolerance of the source body.
- **Visualization:** look at it; run no topology checks.

Compare the mesh volume or bounding box to the source body when fidelity matters. Component count catches stray fragments.

## 5. Reduce, repair, remesh

| Goal | Block | Notes |
| --- | --- | --- |
| Cut file size, keep shape within a distance | **Simplify Mesh by Threshold** | Removes as many triangles as possible within a distance threshold. Best on meshes from implicit bodies; may not preserve sharp edges on imported meshes |
| Cut by a fraction | **Simplify Mesh by Amount** | Less control over fidelity |
| Uniform triangles, fix defects | **Remesh Surface** | Single-threaded and slow on big inputs: simplify first. Edge length at or above the smallest feature; minimum feature size about 5% of edge length. Triangular shape for anything downstream. Can fail with only "Surface meshing errors occurred"; check `block_state()` |
| Faster remesh of large meshes | **Parallel Remesh Surface** | Output can differ between runs when Max Threads > 1 |
| Add triangles | **Refine Mesh** | |
| Flip or fix orientation | **Flip Mesh Normals** | |
| Combine several bodies | **Merge Meshes** | Needed to put multiple bodies in one STL. It only **concatenates the triangle lists**; it is not a mesh boolean, so overlapping meshes stay overlapping and intersecting |

Remesh Surface troubleshooting: clustering triangles, raise growth rate or add a minimum edge length; self-intersections or divots, lower chord height; more fidelity on curves, lower span angle.

## 6. Export

Use **Export Mesh** (Utilities > Exchange): STL, OBJ, PLY, or 3MF, with units and file path as inputs. Use **Export 3MF** when you need color, multi-body assemblies, or beam-lattice export (only beam-based lattices; missing thickness defaults to 1 mm). STL has the widest compatibility.

- **Set units explicitly.** A mesh in mm exported as meters is the most common silent error. Confirm the body's length units and the block's unit input match.
- **One file, many bodies:** Merge Meshes, then export once (STL), or use 3MF for separate objects.
- **Check the file exists and its size** after export (the console runs on the same machine, so read the path). Compare with the section 3 estimate.
- **Export overwrites the target path.** Look at what is at the path before exporting to an existing filename.
- **An export block stays live.** Every upstream change re-meshes and rewrites the file (observed on 6.4.2-rc: a parameter sweep downstream of a 0.1 mm export re-meshed a 3–4 M-triangle part and rewrote a 200 MB STL at each step). Delete the export block (`delete_variable` if it is a variable) as soon as the file is written, and mesh and export only after any sweep, never inside it. See `ntop-notebook-api`'s "Long-running calls".
- Re-importing the file (Import Mesh) is a cheap way to verify units, bounding box, and triangle count end to end.

## 7. Visualization meshes

**Only visualize with the user's permission.** Do not build, show, or capture visualization meshes unless the user asked for it or approved it. Do not build a fine export mesh just to look at something.

- For viewing, an implicit body displays directly; mesh only when the display needs a mesh (scalar-field coloring on a surface, a mesh-only block, or a shareable file).
- Use a coarse AT tolerance (or a coarse tetrahedral evaluation mesh) and keep intermediates hidden.
- For a smooth look, a modest tolerance plus remesh beats a very fine raw mesh; for a faceted look, coarser is fine.
## 8. Report

Report the purpose, block and settings used (tolerance, max edge length, sharpen/remesh), triangle count, checks run and their results, units, output path and file size, and anything not checked. Follow the feedback skill's end-of-session review.
