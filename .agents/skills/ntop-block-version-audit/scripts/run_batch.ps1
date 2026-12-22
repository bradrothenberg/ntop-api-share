<#
Drive nbv_run.py in nTop's Python Console over a list of notebooks, one file per console call.

  .\run_batch.ps1 -Mode registry -OutDir .\out
  .\run_batch.ps1 -Mode audit  -Files .\out\affected_files.txt -OutDir .\out [-Release .\release_6.4.json]
  .\run_batch.ps1 -Mode update -Files .\out\affected_files.txt -OutDir .\out [-Release ...] [-Select both]

-Files     a .txt list (one path per line), a folder (recursive *.ntop) or one .ntop file.
-Select    which updates to act on: 'registry' (newer version of the same overload),
           'release' (only what the release table names) or 'both' (default).
ORIGINALS ARE NEVER OPENED OR OVERWRITTEN. Each file is copied first:
  audit  -> OutDir\work\<name>__<hash>.ntop   (deleted afterwards)
  update -> OutDir\updated\<name>__<hash>.ntop (work copy; checkpoints are saved into it)
An updated file is then saved as the NEXT FILE VERSION next to its original (-SaveTo beside, default):
  <dir>\Wing.ntop      stays as it was (counts as v1)
  <dir>\Wing_v2.ntop   the updated version; a later run on Wing.ntop or Wing_v2.ntop makes Wing_v3.ntop
The number is per file: one higher than the highest Wing_v<N>.ntop already in that folder.
What each version changed (nTop build, blocks updated, status) goes to OutDir\version_history.csv.
-SaveTo outdir keeps the new versions in OutDir\updated\ instead.
-SaveTo replace overwrites the original ONLY when git tracks it with no uncommitted changes
(git's last commit is then the kept original; `git checkout -- <file>` restores it). Any other
file falls back to the numbered version beside it. -VersionTag uses a fixed
suffix instead of a number (Wing_rel6.5.ntop, then _2, _3).
Every open replaces whatever notebook is open in nTop WITHOUT a save prompt.
Results: OutDir\results\*.json, logs: OutDir\logs\*.log, then build_report.ps1 runs.
Needs nTop running with the Python Console panel open (see ntop-notebook-api).
#>
param(
    [Parameter(Mandatory)][ValidateSet('registry', 'audit', 'update')][string]$Mode,
    [Parameter(Mandatory)][string]$OutDir,
    [string]$Files,
    [string]$Release,
    [ValidateSet('registry', 'release', 'both')][string]$Select = 'both',
    [ValidateSet('beside', 'outdir', 'replace')][string]$SaveTo = 'beside',
    [string]$VersionTag,
    [int]$TimeoutMin = 30,
    [switch]$NoCustomBlocks
)
$ErrorActionPreference = 'Stop'
$skillDir = Split-Path -Parent $PSScriptRoot
$ntc = Join-Path $skillDir '..\ntop-notebook-api\scripts\ntc.ps1' | Resolve-Path
$runPy = Join-Path $PSScriptRoot 'nbv_run.py'
$OutDir = (New-Item -ItemType Directory -Force $OutDir).FullName
foreach ($d in 'results', 'logs', 'jobs', 'work', 'updated') { New-Item -ItemType Directory -Force (Join-Path $OutDir $d) | Out-Null }
$fwd = { param($p) ($p -replace '\\', '/') }
$relPath = if ($Release) { (Resolve-Path $Release).ProviderPath } else { '' }

function Invoke-Job($job, $tag) {
    $jobPath = Join-Path $OutDir "jobs\$tag.json"
    [IO.File]::WriteAllText($jobPath, ($job | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
    $out = & $ntc -Lines ("NBV_CFG=r'" + (& $fwd $jobPath) + "'") -File $runPy -TimeoutMs ($TimeoutMin * 60000) 2>&1
    $out | Out-File -Encoding utf8 (Join-Path $OutDir "logs\$tag.console.txt")
    return ($out -join "`n")
}

if ($Mode -eq 'registry') {
    $res = Join-Path $OutDir 'results\registry.json'
    $job = @{ mode = 'registry'; skill_dir = (& $fwd $skillDir); result_path = (& $fwd $res); log_path = (& $fwd (Join-Path $OutDir 'logs\registry.log')) }
    $txt = Invoke-Job $job 'registry'
    if (-not (Test-Path $res)) { throw "Registry job wrote no result. Console said:`n$txt" }
    $r = Get-Content -Raw $res | ConvertFrom-Json
    $final = Join-Path $OutDir ("registry_" + $r.ntop_version + ".json")
    Move-Item -Force $res $final
    "Registry: $($r.count) identifiers from nTop $($r.ntop_version) -> $final"
    return
}

if (-not $Files) { throw '-Files is required for audit/update.' }
$list = if ((Test-Path $Files -PathType Leaf) -and $Files -like '*.txt') { Get-Content $Files | Where-Object { $_.Trim() } }
        elseif (Test-Path $Files -PathType Leaf) { @((Resolve-Path $Files).ProviderPath) }
        else { Get-ChildItem -Path $Files -Recurse -Filter *.ntop -File | ForEach-Object FullName }
$list = @($list)
$i = 0
foreach ($src in $list) {
    $i++
    if (-not (Test-Path $src)) { Write-Warning "Missing: $src"; continue }
    $name = [IO.Path]::GetFileNameWithoutExtension($src)
    $hash = ([BitConverter]::ToString((New-Object Security.Cryptography.SHA1Managed).ComputeHash([Text.Encoding]::UTF8.GetBytes($src.ToLower()))) -replace '-', '').Substring(0, 8)
    $tag = ($name -replace '[^A-Za-z0-9_.-]', '_') + "__$hash"
    $work = Join-Path $OutDir ($(if ($Mode -eq 'update') { 'updated' } else { 'work' }) + "\$tag.ntop")
    Copy-Item -LiteralPath $src -Destination $work -Force
    $res = Join-Path $OutDir "results\$Mode.$tag.json"
    $job = @{
        mode = $Mode; skill_dir = (& $fwd $skillDir); select = $Select
        source_path = (& $fwd $src); work_path = (& $fwd $work)
        result_path = (& $fwd $res); log_path = (& $fwd (Join-Path $OutDir "logs\$Mode.$tag.log"))
        release_path = (& $fwd $relPath); include_custom_blocks = (-not $NoCustomBlocks)
    }
    "[$i/$($list.Count)] $Mode $src"
    $t = Get-Date
    $txt = Invoke-Job $job "$Mode.$tag"
    if (-not (Test-Path $res)) {
        $err = @{ mode = $Mode; source = $src; file_status = 'ERROR'; error = 'no result written (console timeout or closed panel)'; console = ($txt | Select-Object -Last 20) }
        [IO.File]::WriteAllText($res, ($err | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
    }
    $r = Get-Content -Raw $res | ConvertFrom-Json
    "    -> $($r.file_status) in $([int]((Get-Date) - $t).TotalSeconds) s"
    if ($Mode -eq 'audit') { Remove-Item -LiteralPath $work -Force -ErrorAction SilentlyContinue }
    if ($Mode -eq 'update' -and $r.file_status -in 'CURRENT', 'NOT_UPDATABLE', 'ERROR') {
        Remove-Item -LiteralPath $work -Force -ErrorAction SilentlyContinue   # nothing changed: don't leave a copy behind
    }
    elseif ($Mode -eq 'update' -and (Test-Path -LiteralPath $work)) {
        # save the result as the next version of this file; the original is never touched
        # (except -SaveTo replace, where git's last commit is the kept original)
        $dir = if ($SaveTo -eq 'outdir') { Join-Path $OutDir 'updated' } else { Split-Path -Parent $src }
        $replace = $false
        if ($SaveTo -eq 'replace') {
            $null = git -C $dir ls-files --error-unmatch -- $src 2>&1; $tracked = ($LASTEXITCODE -eq 0)
            $null = git -C $dir diff --quiet HEAD -- $src 2>&1; $clean = ($LASTEXITCODE -eq 0)
            if ($tracked -and $clean) { $replace = $true }
            else { Write-Warning "Not replacing $src (git-tracked: $tracked, no uncommitted changes: $clean); saving as a new version instead." }
        }
        if ($replace) {
            $dest = $src; $verNum = 'git'
        }
        elseif ($VersionTag) {
            $dest = Join-Path $dir "${name}_$VersionTag.ntop"
            $k = 2
            while (Test-Path -LiteralPath $dest) { $dest = Join-Path $dir "${name}_${VersionTag}_$k.ntop"; $k++ }
            $verNum = $VersionTag
        }
        else {
            $base = $name -replace '_v\d+$', ''
            $own = if ($name -match '_v(\d+)$') { [int]$Matches[1] } else { 1 }
            $top = (@(Get-ChildItem -LiteralPath $dir -Filter "$base`_v*.ntop" -File -ErrorAction SilentlyContinue |
                    Where-Object { $_.BaseName -match ('^' + [regex]::Escape($base) + '_v(\d+)$') } |
                    ForEach-Object { [int]($_.BaseName -replace '^.*_v', '') }) + $own | Measure-Object -Maximum).Maximum
            $verNum = [int]$top + 1
            $dest = Join-Path $dir "${base}_v$verNum.ntop"
        }
        try {
            if ($replace) { Copy-Item -LiteralPath $work -Destination $dest -Force }   # git holds the original
            else { Copy-Item -LiteralPath $work -Destination $dest }                  # never overwrites
            if ($SaveTo -ne 'outdir') { Remove-Item -LiteralPath $work -Force -ErrorAction SilentlyContinue }
        }
        catch { Write-Warning "Could not write $dest ($($_.Exception.Message)); the update stays at $work"; $dest = $work }
        $r | Add-Member -NotePropertyName versioned_path -NotePropertyValue $dest -Force
        [IO.File]::WriteAllText($res, ($r | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false)))
        # one row per new version: which file it came from, the build, and what changed
        $changed = @($r.blocks | Where-Object { $_.status -like 'UPDATED*' -or $_.status -in 'PARTIAL', 'AUTO_UPDATED' } |
            ForEach-Object { ($_.funcId -replace '<.*', '') + ' ' + $_.version + '->' + (($_.target -replace '^.*\[', '') -replace '\]', '') + " ($($_.status))" })
        [pscustomobject]@{
            date = (Get-Date -Format 'yyyy-MM-dd HH:mm'); source = $src; new_version = $dest; version = $verNum
            ntop = $r.ntop_version; release_table = $(if ($Release) { Split-Path $Release -Leaf } else { '' })
            status = $r.file_status; changes = ($changed -join '; ')
        } | Export-Csv -NoTypeInformation -Encoding UTF8 -Append (Join-Path $OutDir 'version_history.csv')
        "    saved new version: $dest"
    }
}
& (Join-Path $PSScriptRoot 'build_report.ps1') -OutDir $OutDir -Mode $Mode -LogSources $list
