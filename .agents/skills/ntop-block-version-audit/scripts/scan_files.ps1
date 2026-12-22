<#
Offline triage: find which .ntop files contain blocks with an update, WITHOUT opening nTop.
.ntop files store block identifiers as plain text, so this reads them straight from the bytes.

  .\scan_files.ps1 -Root D:\models -Registry .\out\registry_6.4.2.json [-Release .\release_6.4.json] -OutDir .\out

-Registry  JSON written by nbv_run.py in 'registry' mode (list_available_blocks of the target nTop build).
-Release   optional release table (references/release-table.md). Blocks it names are flagged even when
           the registry alone would not see an update (renamed blocks, other overloads).
Writes:  scan_blocks.csv   one row per (file, identifier) that is outdated or unknown
         affected_files.txt  files with at least one update_available / no_successor row (input for run_batch.ps1)
This is triage only: identifiers inside caches or custom blocks count too, and a file that merely
mentions an identifier is listed. The console audit (run_batch.ps1 -Mode audit) is the definitive check.
#>
param(
    [Parameter(Mandatory)][string]$Root,
    [Parameter(Mandatory)][string]$Registry,
    [string]$Release,
    [Parameter(Mandatory)][string]$OutDir
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $OutDir | Out-Null

function Split-Id([string]$id) {
    if ($id -match '^(?<base>[^\[]+?)(\[(?<ver>[0-9]+(\.[0-9]+)*)\])?$') {
        $v = if ($Matches.ver) { [int[]]($Matches.ver -split '\.') } else { [int[]]@(0) }
        return @{ Base = $Matches.base; Ver = $v; VerText = $(if ($Matches.ver) { $Matches.ver } else { 'unversioned' }) }
    }
    return @{ Base = $id; Ver = [int[]]@(0); VerText = 'unversioned' }
}
function Compare-Ver([int[]]$a, [int[]]$b) {
    for ($i = 0; $i -lt [Math]::Max($a.Count, $b.Count); $i++) {
        $x = if ($i -lt $a.Count) { $a[$i] } else { 0 }
        $y = if ($i -lt $b.Count) { $b[$i] } else { 0 }
        if ($x -ne $y) { return [Math]::Sign($x - $y) }
    }
    return 0
}
$skip = '^(core\.|var<|list<|user_func_|floating_comment)'

# registry: base -> newest identifier
$regIds = (Get-Content -Raw $Registry | ConvertFrom-Json).identifiers
$newest = @{}
foreach ($id in $regIds) {
    if ($id -match $skip) { continue }
    $p = Split-Id $id
    if (-not $newest.ContainsKey($p.Base) -or (Compare-Ver $p.Ver (Split-Id $newest[$p.Base]).Ver) -gt 0) { $newest[$p.Base] = $id }
}
$changes = @()
if ($Release) { $changes = @((Get-Content -Raw $Release | ConvertFrom-Json).changes) }

$files = if (Test-Path $Root -PathType Leaf) { @(Get-Item $Root) } else { Get-ChildItem -Path $Root -Recurse -Filter *.ntop -File }
# lower-case names of 3+ chars, as nTop identifiers are; this keeps random binary runs like "Q<_2r>" out
$rx = [regex]'(?<![A-Za-z0-9_.])[a-z][a-z0-9_.]{2,}<[a-z][a-z0-9_,<>.]*>(\[[0-9]+(\.[0-9]+)*\])?'
$rows = New-Object System.Collections.Generic.List[object]
$affected = New-Object System.Collections.Generic.HashSet[string]
$n = 0
foreach ($f in $files) {
    $n++
    Write-Progress -Activity 'Scanning .ntop files' -Status $f.Name -PercentComplete (100 * $n / [Math]::Max(1, $files.Count))
    $text = [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($f.FullName))
    $ids = $rx.Matches($text) | ForEach-Object Value | Sort-Object -Unique
    foreach ($id in $ids) {
        if ($id -match $skip) { continue }
        $p = Split-Id $id
        $status = $null; $target = ''; $why = ''
        foreach ($c in $changes) {
            $hit = ($c.from -and ($c.from -contains $id))
            if (-not $hit -and $c.from_base -eq $p.Base) {
                if (-not $c.to) { $hit = $true }
                else { $t = Split-Id $c.to; $hit = ($t.Base -ne $p.Base) -or ((Compare-Ver $p.Ver $t.Ver) -lt 0) }
            }
            if ($hit) { $status = $(if ($c.to) { 'update_available' } else { 'no_successor' }); $target = $c.to; $why = 'release_table'; break }
        }
        if (-not $status) {
            if (-not $newest.ContainsKey($p.Base)) { $status = 'not_in_registry'; $why = 'unknown to this build' }
            elseif ((Compare-Ver (Split-Id $newest[$p.Base]).Ver $p.Ver) -gt 0) { $status = 'update_available'; $target = $newest[$p.Base]; $why = 'newer_version_in_registry' }
        }
        if (-not $status) { continue }
        if ($status -ne 'not_in_registry') { [void]$affected.Add($f.FullName) }
        $rows.Add([pscustomobject]@{ file = $f.FullName; identifier = $id; version = $p.VerText; status = $status; target = $target; reason = $why })
    }
}
Write-Progress -Activity 'Scanning .ntop files' -Completed
$rows | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $OutDir 'scan_blocks.csv')
[IO.File]::WriteAllLines((Join-Path $OutDir 'affected_files.txt'), [string[]]@($affected | Sort-Object))
# versioned copies written by earlier update runs (<name>_v2.ntop, _v3 ...):
# listed separately so the user can choose originals vs newest versions
$versioned = @($files | Where-Object { $_.BaseName -match '_v\d+$' } | ForEach-Object FullName)
[IO.File]::WriteAllLines((Join-Path $OutDir 'versioned_copies.txt'), [string[]]$versioned)
if ($versioned.Count) { "$($versioned.Count) file(s) look like versioned copies from earlier runs: see versioned_copies.txt" }
"Scanned $($files.Count) file(s); $($affected.Count) affected; $(@($rows | Where-Object status -eq 'update_available').Count) outdated identifier row(s)."
"Wrote $(Join-Path $OutDir 'scan_blocks.csv') and $(Join-Path $OutDir 'affected_files.txt')"
