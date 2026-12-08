# Native construction and inspection

Use a task-owned nTop session. Verify the process/listener identity before Notebook API dispatch, save to a task-owned file, and inspect a timed-out operation's completion receipt before retrying. Do not treat historical PIDs as current ownership evidence.

Measured nTop blocks available in the reference project included:

- `import_mesh<file_path,unit_length_enum>[1.1.0]`
- `implicit_from_mesh<mesh>`
- `remap<real_field,real_field,real_field,real_field>`
- `set_bounding_box<implicit,bounding_box>`
- `smoothen_body<implicit,real,integer,interpolation_enum,bounding_box,blending_side_enum>[1.4.0]`
- `mesh_from_implicit_body_2<implicit,real>`
- `export_mesh<file_path,mesh,unit_length_enum>`

These identifiers are measured examples, not a substitute for checking another installation's catalog. Recipe quantities use SI dimensions; imported/exported STL units must be explicit. Preserve the difference between geometric millimeters and USD/GLB meters.

Expose meaningful controls such as dimensions, incidence, panel offsets and smoothing only when they actually drive the geometry. A hidden unconnected smoothing branch is an available alternative, not applied fairing. Record nominal shell thickness as a construction assumption unless supported by design data.

Avoid blindly treating every source material group as a solid part. Material boundaries can split one surface or combine overlapping pieces. Verify connectivity and orientation after grouping. Cap intended structural interfaces; do not cap a cockpit or cooling opening merely to make a mesh watertight. Check the resulting solid and exported exterior, not only the source triangles.

Export a small pilot before a full assembly. Native meshing of thin or complicated implicit volumes can produce millions of triangles and gigabyte files even with apparently modest tolerances. Use export time, size and geometric error to choose settings; do not infer them from the tolerance label alone. Validate simplification against the native export if a smaller render mesh is needed.

Native `e_OK` establishes successful evaluation, not geometric correctness. Inspect actual extents, sections, connected regions, surface deviation, silhouettes and contact interfaces. Native viewport speckling or missing thin panels may indicate display-resolution issues or defective geometry; determine which before delivery.

Save an API/GUI-authored working notebook, then create a separate organized deliverable. Collapse authored blocks and sections. When modifying saved presentation chunks, require an exact parser round trip and prove that computation content is unchanged. Do not apply a hard-coded container header offset to an unfamiliar version.

The native screenshot CLI used in this project takes an existing output directory with `--screenshot`, and a render configuration with `--renderTestConfig`. It chooses the emitted filename. Verify both file creation and actual pixels. Camera/FOV behavior can differ from Omniverse; use measured transforms and documented crop/lens mapping rather than claiming identical cameras from nominal settings alone.
