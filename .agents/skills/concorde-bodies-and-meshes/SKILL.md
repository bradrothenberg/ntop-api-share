---
name: concorde-bodies-and-meshes
description: How to export surface meshes from the Concorde implicit model: CFD bodies for Styx, render bodies with clean thin edges, the render nacelle, body meshes made by nTop (Mesh from Implicit by AT), and the packed inputs of past runs. Use this whenever a task needs a body or STL of a revision ("export the body of v18", "mesh the nacelle", "the render body looks ragged", "restore the meshes of the runs"), and before a CFD run or a render on a revision that has no body yet.
metadata:
  release: external
---

# Bodies and meshes

A body is a folder `cfd/bodies/<tag>/`. The mesh files are not in git (`.gitignore`); the record `body.json` and the
tables `tables.json` of each body are. The record holds the model hash, the mesh size, the configuration and the counts.

## Which body for which use

| Use | Body | Recipe |
|---|---|---|
| Styx force runs | `cfd/bodies/v<n>`: flight shape, `wbf`, 50 mm, closed | `export_body('<tag>', 'wbf', 0.05)` of `cfd/common.py` with `CONCORDE_TABLES=tables_v<n>_flight.json` |
| Renders and figures of the geometry | `cfd/bodies/v<n>s`: 25 mm, grown by 12 mm and projected onto the exact surface | `tools/render_body_sharp.py` |
| Render nacelle with the scanned nozzle | `cfd/bodies/v<n>_nac` | `tools/nacelle_render_mesh.py` with `CONCORDE_NOZZLE=scan` |
| Bodies with thin walls (nacelles, gear) or for FUN3D sources | nTop mesh, or the fine source of `cfd/fun3d/source_fine.py` | `tools/ntop_mesh.py`, skill `concorde-fun3d-rans` |
| Designs of the study | `cfd/bodies/mdao_*` | `mdao/styx_set.py bodies` |

## CFD body

The function is `export_body(tag, config='wbf', h=0.05)` in `cfd/common.py`. It writes `cfd/bodies/<tag>/body.stl`
and the record, and it returns the existing record when the model hash, the mesh size and the configuration are the
same. `cfd/run_local.py --tag v14 ...` calls it before the solver starts, so the first run of a new tag exports the body:

```
CONCORDE_TABLES=tables_v14_flight.json uv run python cfd/run_local.py --tag v14 --mach 2.0 --alpha 4 --dx 0.05
```

- Flight conditions use the flight shape (`_flight` tables).
- The field is meshed in a sheared frame (z minus the camber height), so the thin wing lies on a grid plane and the
  edges stay clean. The vertices are mapped back. The mesh is closed.
- A body of 50 mm does not hold the nose strake (a plate of 6.35 mm) and cuts the nose probe. A run that needs them
  needs a finer body.
- Do not change the tables during a CFD sweep: the body tag carries the model hash, and a new hash forces a new export.
- A tag is not a body. Before two runs are called a grid pair or a revision pair, compare their body records (volume,
  tables, hash).

## Render body

```
CONCORDE_TABLES=tables_v14_flight.json uv run python tools/render_body_sharp.py --body v14 --out v14s --grow 0.012 --h 0.025 --passes 0
```

A marching-cubes body ends 14 to 24 mm short of a trailing edge with a ragged rim. The render body is the mesh of the
solid grown by 12 mm, projected onto the exact surface. A figure of the geometry shows this body, not a preview mesh.

Render nacelle: the command with all values for v14 is in `cfd/README.md` section 12c. The `--bay` values are read from
the field of the revision (the side faces and wall faces of the nacelle box), so they change when the box changes.

## nTop mesh (Mesh from Implicit by AT)

```
CONCORDE_TABLES=tables_v3_flight.json uv run python tools/ntop_mesh.py recipe --tag v3n --config wbfn --tol 0.004 --tol-fine 0.001 --fine nacelle
uv run --with pymeshlab python tools/ntop_mesh.py body --tag v3n --stl <file from the meshing VM>
```

- The recipe runs with `ntopcl convert` on the GCP Windows meshing VM (`cfd/gcp/ntop_mesh.sh`,
  `cfd/gcp/ntop_mesh_job.ps1`). Heavy meshing does not run on the laptop.
- Sharpen: the user asked for Sharpen on. Measured on the beaded geometry, Sharpen off gives a closed manifold mesh
  without zero-area faces, and Sharpen on leaves non-manifold edges and zero-area faces. Use Sharpen off unless the user
  decides otherwise.
- `tools/ntop_mesh.py` stops when the hash of the body record is not the hash of the current model code.

## Checks of a body

- Closed (0 open edges), no face cuts another, no zero-area face (for a CFD body).
- Largest distance of a vertex to the exact field, and where it is.
- Volume against the revision before.
- Look at the trailing edges, the tips, the junction and the nose (`tools/look_trailing_edge.py`, `tools/ntop_mesh_pics.py`).

## Inputs of past runs

`cfd/inputs/` holds the packed meshes of the runs of 2026-11-29 with SHA-256 values, so that the runs can be made again.

```
uv run python cfd/inputs/restore.py            # all files
uv run python cfd/inputs/restore.py styx       # cfd/bodies/v16, v16f, v16n
uv run python cfd/inputs/restore.py fun3d      # cfd/fun3d/work/v3ls.*
uv run python cfd/inputs/restore.py --check    # compare the files that exist with the manifest
```

A file in git stays below 100 MB: a larger file is packed in xz parts (`cfd/inputs/pack.py`). The raw run data and the
body meshes are in a shared Drive folder (`cfd/README.md` section 11.1).

## GPU

A mesh export and a model evaluation use the workstation GPU. Do not start one during a local render
(`.local/render.lock`). Small jobs can run on the processor with `FIELDLAB_DEVICE=cpu`.
