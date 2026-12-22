---
name: concorde-fun3d-rans
description: How to make a high-quality body-fitted mesh of the Concorde (surface remesh, domain, AFLR3 boundary-layer volume mesh) and run FUN3D Euler or RANS on it, with the mesh report and the comparison with Styx and published values. Use this for any request for FUN3D, RANS, a second solver, a body-fitted mesh, friction drag, y+, or low-speed lift of the Concorde, and when a Styx value below Mach 1 needs a check.
metadata:
  release: external
---

# FUN3D with AFLR3 meshes

FUN3D is the second solver of the project: Euler at Mach 2 as a check of Styx, RANS for friction drag and for
low-speed lift. The record is `cfd/fun3d/README.md` (method in section 3, the v3 work in section 7, the low-speed
recipe in sections 7.10 to 7.12). The general skills `aflr3-mesh-generator` and `fun3d-cfd-runner` describe the tools
on their own; where they differ from this file or from `CLAUDE.md`, the project rules apply.

## Rules

- FUN3D runs on SPARK only. Exception: for the low-speed RANS cases of 2026-11-29 the user chose the CFD VM
  on GCP. Ask before other FUN3D work goes to the VM.
- The meshes must be of high quality at the trailing edge, the leading edge and the junctions. Look at them.
- FUN3D must be alone on the GPUs of the VM. A case that lost its GPU clients ended with an exit code file of 0:
  check each log for the full number of iterations.
- The VM ends TERMINATED. One gcloud command at a time, through IAP (skill `concorde-remote-machines`).
- AFLR3 16.32.51 on the workstation is in another project folder
  (give its path in the variable `AFLR3`, which `cfd/fun3d/run_aflr3_bl.sh` reads): use it, do not change it.

## Pipeline (low-speed RANS, the newest recipe)

| Step | Tool | Output |
|---|---|---|
| 1. Mesh variant of the tables without edge bead, tip round, probe and strake | `cfd/fun3d/tables_knife.py` | `cfd/fun3d/work/tables_<name>_flight.json`. A mesh input, not a geometry revision |
| 2. Fine source surface of the field | `cfd/fun3d/source_fine.py` | `cfd/bodies/fun3d_<name>fine` |
| 3. Remove closed voids inside the solid | `cfd/fun3d/drop_shells.py` | The same body without the inner shell |
| 4. Quality surface: remesh with sizes by zone, projected onto the exact field | `cfd/fun3d/mesh_hq.py` | Surface `<name>hqr`, record `surf_<name>hqr.json` |
| 5. Surface check | `cfd/fun3d/check_surface.py` | Self-intersection, non-manifold edges, smallest angle, distance to the field |
| 6. Domain: symmetry plane and far field (20 c0 to each side) | `cfd/fun3d/make_domain.py` | `work/<mesh>.surf`, `.mapbc`, `domain_<mesh>.json` |
| 7. Volume mesh with boundary layer | `cfd/fun3d/run_aflr3_bl.sh` | `work/<mesh>.b8.ugrid` |
| 8. Mesh report | `cfd/fun3d/mesh_report.py` | `results/mesh_<mesh>/report.html`, layer statistics, y+ |
| 9. Case | `cfd/fun3d/make_case.py` | `cases/<case>/fun3d.nml` |
| 10. Run and pull | `cfd/fun3d/spark_run.sh` (SPARK) or `cfd/fun3d/gcp_run.sh` (VM) | Forces, history, short log in `cases/<case>/` |
| 11. Tables and pictures | `cfd/fun3d/low_speed.py`, `cfd/fun3d/post_fun3d.py`, `cfd/fun3d/compare_styx_fun3d.py` | `cfd/README.md` section 12h |

Commands for the mesh `v16e0ls` (v16 with the elevons at 0 deg; also the mesh of v15):

```
uv run python cfd/fun3d/tables_knife.py tables_v16_flight.json v16e0ke_flight --elevon 0
T=<repository>/cfd/fun3d/work/tables_v16e0ke_flight.json
CONCORDE_TABLES=$T uv run --with scikit-image --with scipy python cfd/fun3d/source_fine.py --tag fun3d_v16e0fine --set v16b
uv run --with scipy python cfd/fun3d/drop_shells.py fun3d_v16e0fine
CONCORDE_TABLES=$T FIELDLAB_DEVICE=cpu uv run --with mmgpy --with scipy --with pymeshlab python cfd/fun3d/mesh_hq.py --name v16e0hqr --source-body fun3d_v16e0fine --clean-passes 3 --no-report --hausd 0.002 --ar 60 --y-cut 2.35 --te-y-min 99 --junction-zone 0.55 --h-te-root 0.010 --h-nose 0.008 --h-fin-corner 0.004 --h-max 0.20 --grad 0.25 --grad-le 0.30 --le-error 0.0012 --h-le-min 0.005 --h-le-max 0.024 --h-te 0.020 --h-tip 0.010 --h-corner 0.003 --h-fin 0.024 --h-junction 0.07
CONCORDE_TABLES=$T FIELDLAB_DEVICE=cpu uv run --with scipy --with pymeshlab python cfd/fun3d/check_surface.py v16e0hqr
uv run --with gmsh --with scipy python cfd/fun3d/make_domain.py --surface v16e0hqr --name v16e0ls --box -550 650 550 -550 550 --far-size 60 --plane-size 0.20 --plane-grad 0.25 --plane-inner -8 90 -40 40 8 --body-bc 4000 --outflow-bc 5000
AFLR3=<path>/aflr3.exe bash cfd/fun3d/run_aflr3_bl.sh v16e0ls 1e-4 1.25 40 1.3 angblisimx=180
uv run --with matplotlib python cfd/fun3d/mesh_report.py v16e0ls
uv run python cfd/fun3d/make_case.py --case r_v16e0ls_m025_a10 --mach 0.25 --alpha 10 --steps 4000 --first 400 --ramp 800 --cfl 1 100 --cflturb 1 50 --freeze 2000 --viscous --reynolds-c0 1e7 --body fun3d_v16e0fine --tolerance 1.0e-15
bash cfd/fun3d/gcp_run.sh mesh v16e0ls
bash cfd/fun3d/gcp_run.sh start auto r_v16e0ls_m025_a10
bash cfd/fun3d/gcp_run.sh status
bash cfd/fun3d/gcp_run.sh pull r_v16e0ls_m025_a10
uv run --with matplotlib python cfd/fun3d/low_speed.py
```

The VM is started and stopped with the gcloud lines of `cfd/fun3d/README.md` section 7.11. Start it only for the
runs the user asked for, and stop it at the end.

## Settings that worked

- Volume mesh: first cell 1e-4 m, growth 1.25, 40 layers asked, `cdfr=1.3`, `angblisimx=180`. Result on `v3ls`: 3.0
  million nodes, 19 layers on 95 percent of the body triangles, no inverted cell, mean y+ 1.3 at Mach 0.5 and 8 deg.
- Boundary conditions: body 4000 (viscous wall), symmetry plane 6662, far field 5000.
- Case: SA-neg, Reynolds number 1e7 on c0, 4000 iterations, first order for 400, CFL 1 to 100 (turbulence 1 to 50) in
  800 iterations, limiter frozen at 2000. Residual drop 9 orders. About 560 s for each case on two A100.
- FUN3D reads the big-endian `.b8.ugrid` of AFLR3 with `data_format = 'stream'` on the VM: no byte swap.
- Mach 2 Euler cases (`cfd/fun3d/README.md` section 3.4): Roe flux, second order, `hvanalbada` limiter, first order
  for 150 iterations, CFL 1 to 25 over 300 iterations, 2500 iterations, limiter frozen at 1500. Before the freeze the
  residual stalls near 1e-6.

## What to check and report

- The mesh report: places with fewer than 10 layers (root trailing edge, fin trailing edge at the symmetry plane, tips,
  ends of the elevons), the largest distance of a surface vertex to the exact field and where it is.
- For each case: the residual drop and the full number of iterations.
- Pressure drag and friction drag apart.
- Which body each set uses: a mesh variant without beads is not the revision itself, and a new remesh adds mesh noise to
  a difference between two geometries.
- Limits to state: one mesh (no grid study), no nacelles, Reynolds number 1e7, steady SA-neg (it can smear a
  leading-edge vortex at 15 deg).

## Inputs in the repository

`cfd/inputs/` holds the surface file and the boundary file of each low-speed mesh, and the volume mesh of `v3ls` in xz
parts (`uv run python cfd/inputs/restore.py fun3d`). AFLR3 makes the other volume meshes again from the surface file;
`cfd/inputs/manifest.json` holds their size and SHA-256. Each case folder holds `fun3d.nml` with all solver settings.

## Findings to keep in mind

- FUN3D Euler and Styx agree at Mach 2 within 0.0006 in CL and 0.0004 in Cm; FUN3D pressure drag is 4 to 5 counts higher.
- At low speed, body-fitted RANS gives more lift than Styx with cells of 0.05 m (`cfd/README.md` section 12h).
- The implicit field of v14 and v16 has a small closed void at the wing root trailing edge; the mesh tools drop it,
  the model is not changed.
