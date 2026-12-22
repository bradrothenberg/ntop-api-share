---
name: concorde-remote-machines
description: Rules and known traps for the machines of the Concorde project other than the workstation: the GCP VMs (CFD VM, render VM, Windows meshing VM), the GB300 and SPARK. Use this before any gcloud, ssh or scp command, before a batch of CFD or render jobs is sent to another machine, when a remote job seems to hang, and when the user asks where a job should run.
metadata:
  release: external
---

# Remote machines

A job on another machine costs money or takes a shared resource. Each start of a VM and each job on the GB300 needs the
request of the user for that job; an approval for one job does not cover the next.

## Which machine

| Machine | Used for | Notes in the repository |
|---|---|---|
| Workstation (one RTX 6000 Ada, 48 GB) | Model evaluation, body export, Styx runs to 12 million cells, local renders, AFLR3 | One GPU job at a time. No model evaluation or mesh export during a render |
| GCP CFD VM (two A100, spot; its name is in the scripts of `cfd/gcp`) | Styx batches, FUN3D low-speed cases | `cfd/gcp/README.md`, `cfd/fun3d/README.md` section 7.11 |
| GCP render VM (one T4) | Omniverse Kit renders | `render/README.md` section 7, `render/gcp/` |
| GCP Windows meshing VM | nTop Mesh from Implicit by AT with `ntopcl` | `cfd/gcp/ntop_mesh.sh`, `cfd/gcp/ntop_mesh_job.ps1` |
| GB300 (shared Windows ARM64 machine with a large GPU) | Styx runs below Mach 1, large grids, runs with nacelles, the design study set | `cfd/queue/v16n/run_cases.ps1`, `mdao/styx/run_cases.ps1`, `cfd/styx_win/README.md` |
| SPARK | FUN3D (the project rule: FUN3D runs on SPARK only) | `cfd/fun3d/spark_run.sh`, `spark_status.sh`, `spark_pull.sh` |

## GCP rules

- SSH and SCP through IAP only. One gcloud ssh or scp at a time: concurrent calls collide on Windows.
- No service-account keys. Do not use a key file that is found on a disk. When gcloud says that reauthentication
  failed, the user must run `gcloud auth login`.
- Every VM ends TERMINATED. Verify it. Write a batch driver so that it stops the VM on every exit path
  (`cfd/gcp/drive_batch.sh` does this in a trap).
- Do not touch a VM that is not of this project. `CLAUDE.md` names one VM that must not be touched.
- Other folders on a VM belong to other projects. To free disk space there is a decision for the user.

## A session on the CFD VM

```
cd cfd/gcp
./start_vm.sh
./push_body.sh <local stl> <remote name>
./push_cases.sh <local cases.txt>
./start_queue.sh
./status.sh
./pull_run.sh <run name> <local dir>
./stop_vm.sh
```

`bash cfd/gcp/drive_batch.sh <batch>` does the whole session for a batch of `cfd/make_queue.py`. The queue is
resumable: a case with exit code 0 in `done.json` is skipped, so a spot preemption loses one case at most.

## Traps (each one happened)

- Never overwrite a script that runs on the VM: bash reads a running script by byte offset. Copy to a new name and
  rename (`cfd/gcp/scp_to.sh`).
- `cd X && nohup job &` keeps the SSH session open until the job ends. Write
  `cd X; nohup setsid job > log 2>&1 < /dev/null &`.
- A pipe into `tail` shows nothing until the SSH ends. It looks like a hang.
- The CFD VM has little free disk. Pull results and delete large files during a long batch; keep `done.json`.
- Files made on Windows can have CRLF line ends. A `sed` patch then does not match.
- Options that are read with `atof` do not take fractions: write `dx=0.0078125`, not `dx=1/128`.
- After each VM start, check that both GPUs are listed.
- FUN3D and Styx do not share the GPUs of the VM: a job that stops the MPS clients ends the other job, and its exit code
  file can still be 0.

## GB300

- It is a shared machine. Work in the own user folder, copy files with scp, and do not take all of the GPU without a
  check of what runs there.
- It is Windows ARM64: the x64 solver runs under emulation, so the setup phase is slow (minutes for small cases, about
  an hour for 130 million cells). Two jobs on the one GPU are useful; three are not faster than two.
- Two solver builds are there: `styx_cs.exe` and `styx_cs_rb.exe` (with `refine_box`). The first build ignores the
  option without a message. The worker script takes the executable name as its fourth argument.
- The worker scripts are resumable (`done.txt` in each run folder). Collect results with `cfd/queue/v16n/collect.py`
  or `mdao/styx_fetch.py`.

## SPARK

- SSH from the workstation was refused when no key of the workstation was accepted. Do not try other keys that are on
  the disk. Tell the user and ask where the work should run.
- Cases run one after the other on the GPU (`cfd/fun3d/spark_chain.sh`).

## After a remote batch

- Pull the small records into the repository (`run.json`, `summary.json`, `done.json`, `console.log`, `history.csv`).
  The fields stay out of git.
- Write in the notes which machine and which build made each run, and the wall time.
- Say which runs did not end. A run that is still in progress is reported as in progress, with no result.
