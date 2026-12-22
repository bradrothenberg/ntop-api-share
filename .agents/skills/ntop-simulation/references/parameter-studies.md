# Parameter studies

Observed on nTop 6.4.0-rc (build 44305), sweeping six dimensions of a cast aluminium
arm housing one at a time (AT mesh → Remesh Surface → robust tet → linear static,
about 330k DOF). Recheck timings and identifiers on the running build.

## Drive it with two scripts, not by hand

- **A case script that runs inside nTop.** It reads the case's parameters from a JSON
  file, sets them, reads the outputs, optionally screenshots, and prints one line,
  `STUDY_RESULT {json}`. Pass the folder in as a global so the script can find its
  files: `STUDY_DIR=r"..."; exec(compile(open(STUDY_DIR+"/case.py").read(), "case.py", "exec"))`,
  sent as a single line through `ntc.ps1`.
- **A driver on the host** (a `uv` script). It writes the case file, sends the exec
  line, parses `STUDY_RESULT`, and appends each result to a `.jsonl` as soon as it
  arrives, so a crash or timeout resumes from the next case. Give it `--plan` (list the
  cases without running), `--only <case>` (rerun one), and a per-case timeout.
- **Check every result before accepting it:** all readout blocks `e_OK` (or
  deliberately skipped), the surface face count under a cap that is known not to
  crash, and the total reaction balancing the applied load. A result that fails a
  check is not written.
- **Restore the original values at the end** by running one more case at the
  baseline values, and confirm a cheap output (mass) matches the baseline before
  leaving the notebook.

## Make each case cost one rebuild

- **Pause builds and set only the values that changed.** Unpaused, every
  `set_block_input()` rebuilds the whole mesh-and-solve chain, even when the value
  is unchanged. With six parameters that was about 600 s per case; paused and
  changed-only, about 100 s.

  ```python
  changed = {k: v for k, v in params.items() if nb.get_block_input(k, "Input") != v}
  with nb.paused_updates(nb.PauseMode.e_BUILDS):
      for k, v in changed.items():
          nb.set_block_input(k, "Input", v, "mm")
  ```

- **Read outputs in pipeline order and time each read.** `get_block_output_meta(name)["value"]`
  waits until that block is built, so the reads double as the wait loop and give a
  per-stage timing (here: AT mesh about 16 s, tet mesh about 70 s, solve under 4 s).
- **Read the outputs from named readout blocks:** mass and volume (Mass Properties,
  with an explicit density and relative error), mesh face, cell, node and DOF counts,
  max displacement and its location, max von Mises and its location, total reaction.

## Meshing for many cases

- **Sharpening inflates AT triangle counts.** At 0.4 mm tolerance a sharpened AT mesh
  had 2.7M triangles, and passing that into Remesh Surface crashed nTop with a stack
  overflow. Turn on AT's own Remesh with a Max Edge Length (3 mm here) to keep it near
  90k, and cap the face count in the driver's checks.
- **A sharpened AT mesh can self-intersect.** The robust tet mesher accepts it; the vki
  volume mesher fails.
- **Remesh Surface fails on some cases** with only "Surface meshing errors occurred"
  (one of 25 cases here). Check `block_state()` on the remesh block after reading its
  count; if it failed, connect the AT mesh straight into the tet mesher's Domain, read
  the rest, then reconnect the remesh path in a `finally`. Run the baseline both ways
  once to calibrate: the AT-direct path read about 1% high in displacement.
- **Expect about ±1% mesh noise in displacement** between geometries. Changes smaller
  than that are not a trend; say so instead of ranking them.

## What to report

- Lead with mass and max displacement. Peak von Mises at a sharp re-entrant corner is
  a singularity and moves with the mesh, so it is not a useful study metric.
- Keep each parameter's sweep separate in charts (one-at-a-time sweeps share only the
  baseline point).

## Screenshots during and after a study

- **Take a case's screenshot before any rewiring.** Rewiring (for example the
  AT-direct fallback and its restore) leaves the result unbuilt, and the screenshot
  comes out blank.
- **Geometry shots don't need the simulation.** nTop can build just the model: clear
  the mesher's Body input (`clear_block_input(mesher, "Body")`) so parameter changes
  rebuild the geometry only, loop over the cases screenshotting the body, then restore
  the parameters and reconnect Body in a `finally`. Each case then costs a geometry
  rebuild rather than the about 100 s of a full mesh and solve. Use this whenever screenshots are retaken or reframed after the
  study has run.
