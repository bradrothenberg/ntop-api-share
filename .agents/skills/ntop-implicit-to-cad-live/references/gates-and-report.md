# Gates, sweeps and the report

## Contents

1. The gates, in order
2. What each gate can and cannot see
3. A second kernel
4. Running a sweep
5. Debugging a failed design
6. Script or judgement
7. The report

## 1. The gates, in order

All gates run on the STEP file **as read back from disk**. The shape in memory is not what the receiver gets.

```python
import gates
field = lambda P: o("all", P)                                    # the finished body, live
seeds = gates.interior_seeds(field, box_lo, box_hi, 12000)       # or your own points inside the body
rep = gates.run(step_path, field, seeds, reach, faces=info["faces"], zone_of=zone_of)
checks, ok = gates.verdict(rep, expected_faces=n_faces)
```

| Gate | How | Default limit |
|---|---|---|
| Structure | Read from the file's text: schema, product, layers, named faces | AP242, one product, every face named |
| Strict read | STEP reader with every repair mode off | valid, declared solids, no free edge, expected faces, tolerance at most 0.01 mm |
| Default read | The same file with the reader's defaults | same counts |
| CAD to model | Sample points on the CAD faces, evaluate the live field there, per face | 99 % within 0.02 mm, worst within 0.1 mm |
| Model to CAD | Witness points on the field, exact distance to the CAD faces, per zone | 99.5 % within 0.05 mm, worst within 0.3 mm |

Witness points are found without any knowledge of the CAD: a ray leaves an interior seed in a random direction and
stops at the first sign change of the field. Seed every region (large bodies, thin bodies, the blend zones)
separately so that each gets its share; a uniform draw in the bounding box almost never lands inside a thin body.
Pass `zone_of` to get the table per zone. Thin plates are covered more evenly when most rays leave across the
thickness (`bias`).

Set the limits from the contract, before the build, and keep them the same for every design of a sweep.

## 2. What each gate can and cannot see

- **CAD to model** misses what the CAD lacks (a feature that was never built has no CAD points on it).
- **Model to CAD** misses what the CAD adds. Use both.
- **Neither sees a face that overlaps itself on the true surface.** Distances there are zero. Only the fold checks
  at build time and the strict read catch it.
- **The field is not a distance.** CAD to model reports field values; they are close to distances where the field's
  gradient is close to one, and can be off by tens of percent elsewhere. Model to CAD uses exact point-to-surface
  distances and is the number to quote.
- **The gates do not know design intent.** A file that passes is faithful to the nTop body and sound as a file. It
  says nothing about whether the body is what the engineer meant.
- **Sampling.** The worst value found is the worst among the samples. Report the number of points, and where the
  worst one is.

## 3. A second kernel

The gates above use one kernel to read the file. A second opinion is worth having before a file leaves:

- Import the STEP into nTop itself (its CAD import uses a different kernel), convert the imported part to an
  implicit body, and probe that body at the witness points with the oracle. Agreement of inside / outside over many
  random points and small values at the witness points confirm that a second reader sees the same solid.
- The real test is the receiving CAD system. If it cannot be driven from here, say plainly that the import there
  has not been tried, and ask the receiver to open one file and report what they see: one solid or several,
  number of faces, names and layers present or not, any import warning.

## 4. Running a sweep

`sweep.run_sweep(designs, one, out_root, restore)` gives each design a folder, a log and a status, and never lets
one design stop the others. The function `one(name, changes, out_dir, log)` does a whole design: set the inputs,
read them back, build, write, gate, and return the record.

- Pick designs that stress the layout, not designs near nominal: each end of every range, combinations that move
  a blend toward the next feature, the thinnest and the thickest, the most swept.
- Compare the designs afterwards: the list of face names, their order and their layers must be identical. A
  different face count that passed its own gates is still a failure of the sweep.
- Keep per design: the STEP, the build record (parameters as read back, layout facts such as where blends ended
  and where vertices fell, fit error and grid per surface, sewing tolerance, timing), the gates record, the log.
- Restore the notebook at the end.

The first sweep usually finds what nominal hides. Expect three kinds of finding: a design outside the layout (a
`LayoutError`, which is a correct answer), a defect in the method that only some designs trigger, and a property
of the notebook nobody had noticed. When one design fails for a reason of the second kind, look for the same cause
in the designs that passed: it is often present there too, just below the threshold that makes a reader complain.
Fix the cause, then rebuild **all** designs with the corrected code, not only the ones that failed.

## 5. Debugging a failed design

- Rebuild offline from the cached points: faces, solid, file and strict read need no nTop, and take seconds.
- An invalid face: `brep.why_invalid(face)` names the kernel's complaint. For a wire that intersects itself,
  sample the pcurve of each edge and look for a parameter that runs backwards.
- Faces that do not close: list the free edges and which faces they belong to.
- A distance gate that fails: the record holds the worst point and its face or zone. Look there first; it is
  usually a boundary of the layout, a crease in the field, or a region left out of the refinement.
- A fit that will not converge: plot the field along one row. A crease or a jump in curvature needs a face
  boundary, not more points.

## 6. Script or judgement

Be exact about this when the user asks whether the conversion can run on its own.

- **Runs as a script, no judgement:** setting a design, solving, fitting, building, writing, gating, and giving
  the verdict. For a model and a kind of parameter change the build was made for, a passing design needs nobody.
- **Was judgement, once:** choosing the layout, the parameterisation of each surface, where zones end, what counts
  as a failure. This is the engineering in the build and it is specific to the model's structure.
- **Still needs someone:** a failure of a kind the script has not met, a design outside the layout, a change to
  the model's structure (a new body, a different kind of junction), and the import into the receiving system.

Say also what a pass means: checked against the limits at the sampled points, not proven. Confidence in a range
comes from the number and spread of designs that passed in it.

## 7. The report

Write it for the receiver of the files.

- **What they get per design**: file format and units, number of solids and faces, the face names and layers, the
  records delivered with the file.
- **How each surface was obtained**: exact from the construction, or solved on the field and fitted, with the fit
  reached.
- **The gates with numbers**, both directions, with the number of points and the place of the worst one.
- **Every zone that is less accurate**, with its worst distance and the cause.
- **Simplifications made**: rows left out of a patch and the widest step this caused, tangents shortened, creases
  fitted through.
- **What was not checked**, first among them the import into the receiving system if it was not tried.
- **What the conversion showed about the notebook**, addressed to whoever owns it.
- **How the method and the report were produced**, if an AI assistant was involved; receivers ask, and it is
  better stated than discovered.

Keep fidelity to the nTop body and validity of the file as two separate statements. A good median with an
unmentioned poor zone is a wrong report.
