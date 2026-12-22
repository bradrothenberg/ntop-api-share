# Routes from an implicit body to CAD, compared

Read this when the route is not obvious, or when someone asks why nTop's converter is not used. Numbers were measured
on nTop 6.3.3 with nTop Automate (`ntopcl`) and OpenCascade; recheck on another build before quoting them.

## Contents

1. The routes side by side
2. nTop's converter blocks, measured
3. When there is no twin
4. Routes that were tried and set aside

## 1. The routes side by side

| Route | What the engineer receives | Accuracy | Cost per design | Use it |
|---|---|---|---|---|
| Surfaces written from the model's laws, junction blends traced on the blend field | One surface per body and side, ruled thin edges, exact arcs, planes and cylinders, tangent blend faces; a few hundred faces | Skins 0.001 mm; traced blends 0.01 to 0.07 mm; run-outs listed | Minutes on the twin, no nTop run | Whenever the model has laws. The main route |
| The same with junctions left sharp | As above with sharp concave corners where the model blends | Exact faces only; off by the blend depth in the corners | Minutes | The guaranteed result for every design, and the fallback per junction. An engineer adds a fillet to a sharp corner in minutes |
| The same with kernel fillets at an equivalent radius | Rolling-ball fillets | 0.2 to 0.4 mm mean, 1 to 2 mm worst in the junction zones | Seconds when the kernel accepts them | A stopgap. The fillet engine refuses neighbouring fillets and thin edges often |
| nTop CAD Body from Implicit Body (Beta) | A solid of bicubic patches "not aligned with the part's features", tangent continuous | To the tolerance asked | A full rebuild plus minutes to hours per body | Bodies with no feature structure; never for an editable solid |
| The same with exact faces as Preserved CAD | Meant to keep given faces where they lie on the body | n/a | Longer than without | Did not keep any face in the test: same output |
| nTop CAD Body from Quad Mesh | Bicubic patches of a subdivision surface | Starts from a mesh; thin edges need a very fine one | Mesh, quad remesh, conversion | Documented as reliable on simple models only; did not finish on one lofted body |
| nTop Simplified Body Representation | An envelope with matched mass properties | Not a geometry conversion | n/a | Mass and clearance studies of lattices, not this job |
| Moving a reference CAD's own faces onto the implicit | The receiver's face layout, displaced | Poor at sharp edges | A displacement solve | Only if the user asks for it; it reuses someone else's geometry |
| A filling surface in a junction that will not trace | A patch | Kernel default angular tolerance is about 0.6 degrees: a visible crease | Seconds | Only if measured under 0.5 degrees at its rim; otherwise leave the junction sharp |

A design can ship three solids: each body alone (closed), their sharp union, and the blended solid. Give every design a
class: all junctions traced, or listed zones left sharp.

## 2. nTop's converter blocks, measured

Block identifiers on 6.3.3 (confirm with `list_available_blocks` on your build):
`cad_body_from_implicit_body<implicit,real,list<brep>>` (inputs Body, Tolerance, Preserved cad),
`cad_body_from_mesh<mesh,integer>`, `quadrangulate_mesh<...>`, `simplified_body_representation<...>`,
`export_part<file_path,part>`, `import_part<file_path,bool,cad_healing_enum,bool>`. Both converter and Export Part run
headless.

| Test | Result |
|---|---|
| Toy body (box, cylinder, one blend), tolerance 0.5 mm | 14 s, 160 faces, STEP 6 MB; one valid closed solid of bicubic patches, 54,000 control points |
| Same, tolerance 0.1 mm | 349 s, 1,011 faces, 41.5 MB, 367,000 control points |
| One lofted body about 400 mm long, tolerance 0.5 mm | 849 s, 847 faces, 288,000 control points, 31 MB; valid closed solid |
| Same, tolerance 0.1 mm | not finished in 45 minutes |
| Same at 0.5 mm with the two exact skins as Preserved CAD | 1,472 s; output identical, no preserved face used |
| Quad mesh route on the same body | not finished in 45 minutes |

Things to know: nTop writes STEP as AP242 in metres. Export Part does not write multi-body parts. A block that fails
during `ntopcl` is silent (the log says the notebook was built and the exit code is 0); the missing output file is
the only sign, so judge every headless run on its files. nTop has no block to author NURBS skins, B-rep lofts,
booleans or fillets, which is why the surfaces are written in an outside kernel.

What nTop is good for in this job: producing the witness mesh, and reading the finished STEP back as a second kernel
(Parasolid). It can also write a Parasolid `.x_t` of the imported STEP for receivers who prefer it.

## 3. When there is no twin

If porting is not worth it, `ntop-implicit-to-cad-live` builds the file from the running notebook instead: surface
points are solved on the live field and faces get a fixed, designed layout. Otherwise:

Port the notebook to numpy: read the custom blocks and build scripts, reproduce interpolation kinds and any iteration
the notebook runs (an iterated offset or gap law must be iterated the same number of times), and check the port
against a mesh of the nTop body. The check then has the mesh's own accuracy, a few hundredths of a millimetre, so
values below 0.05 mm are at the floor of the check.

For bodies defined by tables rather than laws: write the assembly as a field straight from its table definition, check
it against the mesh, take rows of points on that field in parallel planes, interpolate, and sew the new faces in place
of the ones they replace, with a short run-in at each rim. Reached: 87 to 99 % within 0.05 mm in the rebuilt zones,
against 19 to 63 % for smooth skins joined sharply. Tables often hold cliffs and slits where one body was read through
another; they cannot be converted table by table.

The mesh as the only description of the body: vertices of an nTop mesh lie on the implicit surface within 0.0003 mm at
the 99th percentile, and a local quadratic fit through them gives targets within 0.024 mm of the field on average
(0.06 mm at the 90th percentile, 0.28 mm at the 99th). Good enough to check a CAD model, marginal as its only source.

## 4. Routes that were tried and set aside

- **Sliced lofts** (sections cut from the field, lofted in the kernel): 0.02 to 0.05 mm, and the section count grows
  with accuracy. Replaced by surfaces written in the laws' own spline space, exact along the section.
- **Kernel union of the bodies**: passed at nominal with a thin margin on tolerance, failed silently on swept designs.
  Replaced by split, select and sew.
- **Small-face repair in the kernel** to remove slivers: it either changed nothing or loosened edges a hundredfold.
  Slivers have a cause in the model (a grazing cut); remove the cause.
- **Carrying a blend to its geometric end** where the bodies stop touching: no edge for the blend to end on. End it
  with a run-out or a plane end face earlier, and list the zone.
