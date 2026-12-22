# Worked example: numbers, timings and how the work was organised

Evidence from finished jobs, to set expectations. It is not a template: the face counts, tolerances and timings belong
to those models. The models were assemblies of thin lofted bodies meeting plate-like bodies, with blended junctions,
mirrored about a centre plane.

## Three models, three situations

| Model | Built from | Result (share of nTop mesh vertices within 0.5 mm of the STEP) |
|---|---|---|
| A: an analytic profile swept along laws, plane and cylinder cuts, sharp unions | the formula and the laws | 99.9 % (99.3 % within 0.05 mm); 148 faces, built in 26 s |
| B: the same lofts, plus plates defined by overlapping tables | the formula; smooth skins fitted to the table surfaces; later rows on a field written from the tables | 94.1 %, then 97.8 % after the junction zones were rebuilt from field rows |
| C: section splines with laws along the loft, blended junctions | the splines and laws; junction faces traced on the blended field | 99.6 %, then 99.7 % (98.2 % within 0.05 mm); 264 faces |

Model A converts cleanly because everything in it has a closed form. Model B shows the cost of tables: the lofts are
as good as A's, the plates are the weak part. Model C is the main route of this skill.

## Model C in detail

- Skins against the model, away from blends: mean 0.0006 mm, 99 % within 0.005 mm, 99.9 % within 0.01 mm.
- Whole surface by area: 99.8 % within 0.5 mm.
- nTop mesh to CAD: mean 0.016 mm; 0.33 % of vertices beyond 0.5 mm, 0.03 % beyond 2 mm, worst 2.7 mm, all in
  run-outs and in junction ends left sharp.
- Traced junctions: mean 0.000 to 0.005 mm, worst 0.00 to 0.07 mm. Before tracing, with kernel fillets: 0.2 to 0.4 mm
  mean, 0.8 to 1.9 mm worst.
- Blend rims: 94 % of the length tangent within 0.1 degree.
- Largest edge tolerance 0.007 mm; 6 faces under 1 mm2, all from one grazing cut in the notebook.
- One valid closed solid with the default reader. Later found not valid with repair off: see the strict read in
  [export-and-gates.md](export-and-gates.md). The rebuilt writer (split, select, close; exchange clean-up) passes the
  strict read and imports into nTop with healing off as the declared bodies.

## Time per stage (64-core workstation)

| Stage | Time |
|---|---|
| Six bodies | 40 s |
| Sharp half | 40 s |
| Blend rows for three junctions | 4 min |
| A fourth blend and both splices | 3 min |
| Gate (exact distances included) | 90 s |
| Both files | 30 s |
| Boolean-free rebuild: bodies, sharp solid, four files, one design, 6 processes | about 6 min |

The slow parts were never compute. They were reading the model and the reference CAD, deciding the structure, and
kernel refusals. Plan the time there.

## What a sweep did to a builder tuned at nominal

The junction builder with typed stations and one face layout per junction was run unchanged on three swept designs:

| Design | Outcome |
|---|---|
| A plate bowed a few millimetres further | every stage ran, junctions as good as nominal: the solvers work from the fields |
| A longer lofted body | one thin edge slid past the plate; rows solved, layout gone, 56 free edges, all junctions of that group left sharp |
| A taller plate | a boolean returned nothing; the build delivered a "valid closed solid" with a body missing |

From this: no kernel booleans, a count against an expected table, junctions in stretches, the junction signature.

## Organising the work

| Stage | Who | In parallel with |
|---|---|---|
| A. Read the reference CAD: layers, face-split rules, fillet ownership | a reader | B |
| B. Read the nTop model: bodies, laws, joins, blend widths, cuts | a reader | A |
| C. One surface builder per body, each ending with its own measurement | processes; separate agents only if the bodies differ in kind | each other |
| D. Join, blend, label | one assembler | n/a |
| E. Measure the delivered file both ways | an independent verifier that gets only the file, the twin and the nTop mesh | F |
| F. Open the file as the receiver would: layers, names, slivers, tolerances | a reviewer | E |

Lessons on process:

- Keep all nTop console work in one agent; two console sessions must never overlap.
- An independent verifier is worth its cost; a large team of specialists was not. One builder, one verifier and
  scripted checks cover the job. Agents that plan, criticise and re-plan before building spent most of their budget
  before the first surface existed.
- Build and prove the gate tools first, on planted defects. Twice a first measurement was wrong because of the ruler
  (a tessellation; sample points outside thin faces), not the part.
- Write acceptance criteria after a first measurement of the source. Criteria written blind ("exactly N faces", "no
  defect reported") failed as worded and had to be amended.
- Run the builder on swept designs in the first hours, not after it is finished at nominal.
- Time-box the junction tracer and decide in advance what ships sharp.
- Say up front which route is being used and what a reference CAD is used for.
