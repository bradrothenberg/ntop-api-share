# Export and gates: writing the STEP and proving it

Function names refer to `scripts/occ_kit.py`.

## Contents

1. Structure: what the receiver opens
2. Writing the file
3. The gates, in order
4. Strict read
5. Deviation, both ways
6. Read-back in nTop as a second kernel
7. Making a build honest: expected table, constant scan, planted defects
8. Batch over a sweep
9. What goes in the report

## 1. Structure: what the receiver opens

A bare solid is half a deliverable. Agree, or read from the receiver's reference CAD:

- which layers exist and what is on each; layer colours;
- body and shell names;
- how a body is split into faces (two sides of a closed section split at its front, splits at stations, one ruled edge face);
- which body owns the faces of a fillet;
- solid, open shells per layer, or both; units; schema.

A set that worked, per design:

| File | Content |
|---|---|
| `<product>_<id>_blended.step` | one closed solid, junctions traced (or listed ones sharp) |
| `<product>_<id>_sharp.step` | one closed solid, every blend width zero |
| `<product>_<id>_surfaces.step` | the receiver's form: the joined skin once, then one open shell per layer shell |
| `<product>_<id>_components.step` | one closed solid per body, nothing fused |
| `<product>_<id>.manifest.json` | what the files hold: bodies, names, layers, class, sharp zones, declared tolerance, rigid transforms of moving bodies |
| `<product>_<id>.build.json` | provenance: every file read with its hash, model version, timings, measured tolerances |

One product name in every file and design. Status or verdict words go in the file name or manifest, never in the
product name. A closed solid per part is often optional for the receiver; a structure like theirs is not.

## 2. Writing the file

`write_step(path, product, items, uncertainty_mm)`; each item is a shape with name, layer, colour and a list of
`(face, name, layer, colour)`.

- **AP242, millimetres.** The schema setting only takes after the writer object exists (`write_step` handles it);
  otherwise the file is AP214.
- **Colours in sRGB.** The kernel's default colour type writes visibly darker colours.
- **Header uncertainty = measured.** Write, read back, take the largest edge or vertex tolerance of the shape as read,
  round up (`declared_uncertainty`), and rewrite if the first value was too low. A header that promises less than the
  file holds is a defect a careful receiver will find.
- **Clean up first** with `for_exchange` (unify, tighten, bounded pcurves).
- **File size** comes from dense spline faces. Analytic surfaces are free; interpolated blend faces are the heavy
  ones (a 180-face solid grew from 17 to 41 MB when dense junction faces were added).
- `scan(path)` reads schema, units, products, layers, face names and the header value from the file text, without a
  kernel. Use it to check structure on every file of a batch.

## 3. The gates, in order

All on the file as read back, never on the shape in memory.

| # | Gate | Tool | Pass |
|---|---|---|---|
| 1 | File structure | `scan`, `step_audit.py` | schema, unit, one product, layers, every face named |
| 2 | Strict validity | `step_audit.py --require-closed --expected-solids N` | valid with repair off; same counts with repair on; no free edge |
| 3 | Tolerance | `step_audit.py --max-tolerance` | within the limit; header not below measured |
| 4 | Small faces, meshability | `step_audit.py --allow-small-faces`, tessellate each face at 0.5, 0.1, 0.02 mm | none unlisted; every face meshes |
| 5 | CAD to model | points on the CAD faces evaluated in the twin | worst value under the skin limit outside listed zones |
| 6 | Model to CAD | `exact_distance.py` with nTop mesh vertices | share within 0.05 mm and worst point, whole and per zone |
| 7 | Counts | expected table | bodies, solids per body, named faces all present |
| 8 | Second kernel | nTop read-back | declared body count, each body meshes closed, volume agrees |
| 9 | Eyes | shaded picture by layer; a map of points beyond 0.3 mm | looked at |

## 4. Strict read

`read_step(path, fix=False)` switches off every repair mode of the STEP reader. The switch must be set between
`ReadFile` and `TransferRoots`; set earlier it is silently reset, and a probe that does this wrong reports every file
as fine. The function checks that the reader kept the setting.

Why it matters: a solid that was "one valid closed solid" with the default reader was not valid with repair off, had
a largest tolerance of 0.004 mm as written and 0.007 mm after the reader's repair, and arrived in a Parasolid-based
system as 264 one-face bodies with healing off. Causes found, each with its cure:

| Cause | Cure |
|---|---|
| Unbounded 2D line as pcurve on a shortened iso-parametric edge | `bounded_pcurves` |
| A surface cut at stations, then trimmed: pcurves lost on shortened edges | faces as parameter rectangles of one surface |
| Two faces of one surface sharing an edge | `unify` |
| A sliver face next to a normal one (a grazing cut) | remove the grazing cut in the model |
| Self-intersecting wires where two nearly coincident bodies were united | make the bodies share one surface, or separate them by more than the tolerance |
| Faces with a collapsed side | end blends on a plane end face, never on a point |

A kernel volume far from the mesh volume on the strict read is another symptom of a file the reader had to guess at.

## 5. Deviation, both ways

- **Model to CAD.** Vertices of the nTop mesh, exact distance to the CAD faces (`exact_distance.py`; about 3 minutes
  for 18,000 points on 48 processes; sample if the mesh is large). Report mean, share within 0.05 and 0.5 mm, worst
  point with its coordinates, and the same per zone (`--zones`). Junction zones separately from the rest.
- **CAD to model.** Points inside the CAD faces (`points_in_face`, or tessellation vertices) evaluated in the twin.
  Weight by area if you quote a share. Guard against a wrong twin with a coarse comparison to the nTop mesh.
- A tessellation of the CAD is a coarse screen only. Triangle centroids of a 0.1 mm tessellation showed 0.02 mm of
  error that was not there; long blend faces showed 0.2 to 0.35 mm that was not there.
- The nTop mesh has its own flakes at near-contacts. A worst point on a flake is reported as such, not removed.
- Never use an import of the reference CAD into nTop as a measuring reference without checking it: an import was
  seen to split shells into loose faces, drop faces from the mesh and move trimmed boundaries by millimetres.

## 6. Read-back in nTop as a second kernel

Import Part with healing set to None and Check model on, headless, then per body a Mesh from CAD Body exported as
STL, and Python checks on each mesh (open edges, non-manifold edges, orientation, pieces, volume).

- Pass: body count as declared, face count as declared, every body's mesh closed and of the right volume.
- nTop prints nothing for Check model headless, and imports a solid with a reversed or missing face without a
  message. "No defect reported" cannot be read from nTop; the verdict rests on what is measured.
- Healing levels change the result (None and Basic gave 264 bodies, Deep gave 1 body with two faces fewer). The
  claim to make is "imports with healing off", which is what the receiver's system will be asked to do.
- A failed block in a headless run is silent; a missing output file is the only sign.
- nTop works in metres when it writes STEP itself; a file you wrote in millimetres imports correctly.

## 7. Making a build honest

- **Expected table.** Per layout: the bodies, solids per body, named primary faces. Every build is counted against
  it and exits with a non-zero code on any shortfall. Freeze it from a build you inspected by hand.
- **Inherited defects list.** Before running a stage on a model with known defects, write down which failures are
  expected and why. Anything outside the list is a failure of the new code.
- **Constant scan.** A test that lists every numeric literal in the build code against a short whitelist (0, 1, 2,
  0.5, powers of ten, named tolerances). The same scan on a builder tuned at nominal found 35 typed stations.
- **Planted defects.** Prove each gate on files with a known fault before trusting its "pass": a missing face, a
  face 0.06 mm off over a small patch, an inside-out body, one vertex 1 mm off, a kink of 2 degrees over a short
  length of a long seam. Gates that sample by a fixed count per edge or per face miss the small ones: sample by
  length and by area.
- **Hold-out designs.** Build a few designs once with frozen code and no edits.
- **Provenance.** The build file lists only the files really opened, with hashes. No mesh and no earlier output
  should appear there: the geometry comes from the model alone.

## 8. Batch over a sweep

One command, parameter file in, files and JSON out, exit code 2 on any failure. Run designs in parallel processes
(about 6 minutes per design for bodies, sharp solid and four files with 6 processes on a workstation). Record per
design: class, sharp zones with worst distance, path taken, tolerances, timings, and which witness was used for each
check. Report the pass rate and every failure with its cause; never the pass rate alone.

## 9. What goes in the report

- How the geometry was obtained, in three sentences, including what the reference CAD was and was not used for.
- A table of checks with measured values on the files as read back.
- Per junction: what the model has, what the file has, mean and worst distance.
- What is still approximate, each with place, size and reason.
- Defects found in the notebook, with the suggested change.
- What was tried and not kept, if it saves the reader from trying it.
