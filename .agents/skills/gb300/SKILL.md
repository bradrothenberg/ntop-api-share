---
name: gb300
description: Connect to and work on a shared NVIDIA GB300 workstation (ssh gb300, <gb300-ip>, Windows 11 ARM64, 72 cores, 495 GB RAM, 256 GB GB300 GPU). Covers the exclusive checkout in a team chat channel, the SSH host entry and key location, the PowerShell remote shell and its quoting traps, file copy with scp, background jobs that survive a disconnect, the tools that are and are not installed, and the fixes for "Permission denied", "Bad owner or permissions" and timeouts. Use whenever the user wants to connect to, check, copy files to, or run something on the GB300, the "NVIDIA box", the "Dell GB300" or DESKTOP-U8M2D6O - also when they just say "run this on the GB300", "is the GB300 free", or "ssh to the GB300 fails".
metadata:
  release: external
---

# GB300 workstation

All facts below were measured on 2026-11-17 from the user's laptop unless a line says otherwise.
Measure again if a result looks wrong; do not guess.

| Item | Value |
|---|---|
| Machine | Dell workstation, name `DESKTOP-U8M2D6O` |
| SSH | `ssh gb300` (host entry for `<gb300-ip>`, port 22) |
| RDP | `<workstation-ip>` (from IT on 2026-09-01; not tested since) |
| OS | Windows 11 Pro Insider Preview 10.0.28120, ARM64 |
| CPU | Grace A02P, 72 cores |
| RAM | 495 GB |
| GPU 0 | NVIDIA RTX PRO 4000 Blackwell SFF, 24 GB (display) |
| GPU 1 | NVIDIA GB300, 256 GB |
| Disk | `C:` only, 2,349 GB free of about 3,800 GB |
| Account | local account `<host>\<user>`, in the Administrators group |
| Home | `<user home>` |
| IT contact | `<it-contact>` (accounts, SSH and RDP access) |

The address is private. The laptop must be on the office network or the VPN.

## 1. Check out the machine first

Use is exclusive. A team chat channel (`<checkout-channel>`) holds the state.
A member writes one word there, and the Claude bot in the channel answers:

- `status` - who holds the machine
- `checkout` - take it when it is free
- `request` - ask the current holder to hand it over
- `checkin` - release it

Procedure:

1. Read the channel (the bot answers in threads) and find the last `checkout` or `checkin`.
2. If another person holds the machine, stop and tell the user. Do not start compute.
3. If the machine is free, ask the user to write `checkout`. Post in the channel only if the user told you to.
4. When the work is done, remind the user to write `checkin`.

A short read-only look (`hostname`, `nvidia-smi`, a directory list) does not need a checkout.
Anything that uses the CPU, the GPU, or much disk does.

## 2. Connect

```powershell
ssh gb300
```

Non-interactive check, for an agent session:

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 gb300 hostname
```

The answer must be `DESKTOP-U8M2D6O`. `BatchMode=yes` makes ssh fail instead of waiting for a
password, so a broken key shows at once.

How the login is set up:

- `~/.ssh/config` on the laptop has `Host gb300 <gb300-ip>`, user `<user>`, key `~/.ssh/id_ed25519`.
- The account is an administrator. For administrators, the Windows SSH server reads keys from the
  shared file `C:\ProgramData\ssh\administrators_authorized_keys`, not from the account's own
  `.ssh\authorized_keys`. The laptop key is in that shared file.
- That file belongs to all administrators of the machine. Do not edit it. Key changes go through the IT contact.
- The agent cannot type a password. If key login fails, the user or IT must repair it.

## 3. The remote shell is PowerShell 5.1

There is no `cmd` syntax and no PowerShell 7 (`pwsh` is not installed).

- Chain commands with `;`. `&` and `&&` are errors.
- Send remote commands from the **Bash tool**, in single quotes. Double quotes inside then arrive intact:

```bash
ssh -o BatchMode=yes gb300 '"free GB on C: " + [math]::Round((Get-PSDrive C).Free/1GB,0)'
```

- Do not send them from the local PowerShell tool. Windows PowerShell 5.1 removes the inner double
  quotes, and the remote shell then reads a quoted path as a command to run.
- Add `2>/dev/null` in Bash to hide the client's key-exchange warning.
- For more than one or two statements, copy a `.ps1` file and run it with `-File`.
  The execution policy is `Unrestricted`, so no bypass flag is necessary:

```bash
scp -o BatchMode=yes job.ps1 gb300:work/job.ps1
```

```bash
ssh -o BatchMode=yes gb300 'powershell -NoProfile -File work\job.ps1'
```

## 4. Copy files

`scp` works in both directions. A remote path without a drive letter is relative to the home folder.

```bash
scp -o BatchMode=yes local_file.dat gb300:work/local_file.dat
```

```bash
scp -o BatchMode=yes -r gb300:work/results ./results
```

`tar.exe` and `robocopy` are on the machine for packing and for local copies.
A file copy round trip gave an identical file on 2026-11-17. Transfer speed was not measured.

## 5. Jobs that must survive a disconnect

A process started with `Start-Process` dies when the SSH session closes (tested).
A process created through CIM stays alive (tested). It has no console, so the job must write its own log.

Put this at the top and bottom of the job script:

```powershell
Start-Transcript -Path job.log | Out-Null
# ... the work ...
Stop-Transcript | Out-Null
```

Start it. The command prints the process ID:

```bash
ssh -o BatchMode=yes gb300 '(Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine="powershell -NoProfile -File run.ps1"; CurrentDirectory="<user home>\work"}).ProcessId'
```

Check it later (replace 12345 with the process ID):

```bash
ssh -o BatchMode=yes gb300 'if (Get-Process -Id 12345 -ErrorAction SilentlyContinue) { "running" } else { "finished" }; Get-Content work\job.log -Tail 20'
```

`CurrentDirectory` must be a full path. Validate with a job of less than one minute before a long run.

## 6. What is installed

On `PATH` in an SSH session: `git`, `tar`, `robocopy`, `nvidia-smi`, Windows PowerShell 5.1.

Not on `PATH`: `python`, `uv`, `pwsh`, `cl`, `cmake`.

- The CPU is ARM64. x64 programs run under emulation; the Styx research solver ran that way in November 2026.
- Other users compiled their dependencies for ARM64 from source.
- If a job needs Python or a compiler, look in the user's own folders first, then ask the user. Do not
  install machine-wide software without the user's approval; other people share this machine.

GPU state:

```bash
ssh -o BatchMode=yes gb300 'nvidia-smi --query-gpu=index,name,memory.total,memory.used,utilization.gpu --format=csv'
```

Use GPU index 1 for compute. GPU 0 drives the display.

## 7. Rules on the shared machine

- Work only inside `<user home>`. Make one folder per project. Existing folders: `x47b-delta`, `starship`.
- Do not delete, move or open files of other users. Chase keeps downloads for an OEM demo on the machine.
- Check free disk space before a large run. Tell the user if it gets low; do not clean up files you did not make.
- Remove test files that you made.
- Do not change system settings, services, or the SSH server configuration.

## 8. Troubleshooting

**`Permission denied (publickey,password,keyboard-interactive)`**
The server did not accept the laptop key. Find which key is offered:

```bash
ssh -v -o BatchMode=yes gb300 hostname 2>&1 | grep -E "Offering public key|Server accepts key"
```

The key must be `~/.ssh/id_ed25519`. If it is offered and refused, the key is gone from the shared
administrators file. Tell the user and ask the IT contact to add the content of `id_ed25519.pub` again.
Do not try the laptop's other keys or other user names; the permission check of the agent denies that.

**`Bad owner or permissions on .../.ssh/config`**
This is a fault on the laptop, and it stops ssh to every host. The `.ssh` folder gives a second account
(`<laptop>\nTop`) full control, and a file that the Edit or Write tool rewrites inherits that entry. Restore the list:

```powershell
icacls "$env:USERPROFILE\.ssh\config" /inheritance:r /grant:r "BUILTIN\Administrators:(F)" "NT AUTHORITY\SYSTEM:(F)" "<laptop>\<user>:(M)"
```

Then confirm with `ssh -G gb300`.

**Timeout or no route**
Check that the laptop is on the office network or the VPN. On 2026-10-25 the user could not
reach the machine and asked the machine's admin in the checkout channel. Ask the admin if the network is good and the machine does not answer.

**The remote shell tries to run a file path**
Inner double quotes were lost. Send the command from the Bash tool in single quotes (section 3).

**A background job is gone after the session closed**
It was started with `Start-Process` or as a plain child of the session. Use the CIM method in section 5.

**New laptop or new key**
Ask the IT contact for SSH access, then add the `Host gb300` entry to `~/.ssh/config`. An administrator account
cannot use its own `.ssh\authorized_keys`; the key must go in the shared administrators file.
