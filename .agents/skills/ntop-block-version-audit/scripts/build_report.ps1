<#
Aggregate OutDir\results\<mode>.*.json into CSV + Markdown.
  .\build_report.ps1 -OutDir .\out -Mode update
Writes <mode>_files.csv, <mode>_blocks.csv and <mode>_report.md in OutDir.
#>
param([Parameter(Mandatory)][string]$OutDir, [Parameter(Mandatory)][ValidateSet('audit', 'update')][string]$Mode,
      [string[]]$LogSources)   # source files processed in this run; only these go to the manual-fix log
$ErrorActionPreference = 'Stop'
$results = Get-ChildItem (Join-Path $OutDir 'results') -Filter "$Mode.*.json" | ForEach-Object { Get-Content -Raw $_.FullName | ConvertFrom-Json }
$files = foreach ($r in $results) {
    $b = @($r.blocks)
    [pscustomobject]@{
        file = $r.source; status = $r.file_status; ntop = $r.ntop_version
        updated = @($b | Where-Object { $_.status -like 'UPDATED*' }).Count
        partial = @($b | Where-Object status -eq 'PARTIAL').Count
        not_updatable = @($b | Where-Object { $_.status -in 'NOT_UPDATABLE', 'no_successor' }).Count
        outdated = @($b | Where-Object status -eq 'update_available').Count
        new_version = $r.versioned_path; error = $r.error
    }
}
$blocks = foreach ($r in $results) {
    foreach ($b in @($r.blocks)) {
        if (-not $b -or $b.status -eq 'current') { continue }
        [pscustomobject]@{
            file = $r.source; scope = $b.scope; block = $b.block; kind = $b.kind; from = $b.funcId; to = $b.target
            status = $b.status; code = $b.code; reason = $b.reason
            detail = (@($b.detail) + @($b.notes) + @($b.warnings) | Where-Object { $_ }) -join ' || '
        }
    }
}
$files | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $OutDir "${Mode}_files.csv")
$blocks | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $OutDir "${Mode}_blocks.csv")

$md = New-Object System.Collections.Generic.List[string]
$md.Add("# Block version $Mode - $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
$md.Add('')
$md.Add("nTop build: $(@($results.ntop_version | Where-Object { $_ } | Sort-Object -Unique) -join ', ')  ")
$md.Add("Files: $(@($files).Count)")
$md.Add('')
$md.Add('| File status | Count |'); $md.Add('|---|---|')
$files | Group-Object status | Sort-Object Name | ForEach-Object { $md.Add("| $($_.Name) | $($_.Count) |") }
$md.Add('')
if ($Mode -eq 'update') {
    $md.Add('## Not updatable, by reason'); $md.Add(''); $md.Add('| Code | Blocks |'); $md.Add('|---|---|')
    $blocks | Where-Object { $_.status -in 'NOT_UPDATABLE', 'no_successor' } | Group-Object { if ($_.code) { $_.code } else { $_.status } } |
        Sort-Object Count -Descending | ForEach-Object { $md.Add("| $($_.Name) | $($_.Count) |") }
    $md.Add('')
    $man = @($blocks | Where-Object status -eq 'PARTIAL')
    if ($man.Count) {
        $md.Add('## Needs a manual step in the GUI'); $md.Add('')
        $man | ForEach-Object { $md.Add("- ``$([IO.Path]::GetFileName($_.file))`` / $($_.block): $($_.detail)") }
        $md.Add('')
    }
}
$md.Add('## Outdated identifiers'); $md.Add(''); $md.Add('| From | To | Status | Files |'); $md.Add('|---|---|---|---|')
$blocks | Group-Object from, to, status | Sort-Object Count -Descending | ForEach-Object {
    $g = $_.Group[0]; $md.Add("| ``$($g.from)`` | ``$($g.to)`` | $($g.status) | $(@($_.Group.file | Sort-Object -Unique).Count) |")
}
if ($Mode -eq 'update') {
    $nv = @($files | Where-Object new_version)
    if ($nv.Count) {
        $md.Add(''); $md.Add('## New versions saved (originals untouched)'); $md.Add('')
        $nv | ForEach-Object { $md.Add("- ``$($_.file)`` -> ``$($_.new_version)`` ($($_.status))") }
    }
}
[IO.File]::WriteAllLines((Join-Path $OutDir "${Mode}_report.md"), [string[]]$md, (New-Object Text.UTF8Encoding($false)))
"Report: $(Join-Path $OutDir "${Mode}_report.md")"

# ---- manual-fix log: every kind of block the skill couldn't fix, so the skill can learn from it.
# One entry per (from, to, code). Holds block identifiers, codes and counts only: no file names,
# paths or values. Claude fills in "Manual fix" after asking the user how they fixed it.
if ($Mode -eq 'update') {
    $logPath = Join-Path (Split-Path -Parent $PSScriptRoot) 'manual-fix-log.md'
    if (-not (Test-Path $logPath)) {
        [IO.File]::WriteAllText($logPath, "# Manual fix log - ntop-block-version-audit`n`nBlocks the skill could not update by itself, and how they were fixed by hand.`nRead this before changing the skill. Identifiers and reason codes only: no file names, paths or values.`n", (New-Object Text.UTF8Encoding($false)))
    }
    $log = [IO.File]::ReadAllText($logPath)
    $ver = @($results.ntop_version | Where-Object { $_ } | Select-Object -First 1)
    $today = Get-Date -Format 'yyyy-MM-dd'
    $new = 0; $seen = 0
    $norm = { param($p) ($p -replace '\\', '/').ToLower() }
    $only = @($LogSources | ForEach-Object { & $norm $_ })
    $open = $blocks | Where-Object { $_.status -in 'NOT_UPDATABLE', 'PARTIAL', 'no_successor', 'still_on_disk' } |
        Where-Object { -not $only.Count -or ($only -contains (& $norm $_.file)) }
    foreach ($g in ($open | Group-Object { "$($_.from)|$($_.to)|$(if ($_.code) { $_.code } else { $_.status })" })) {
        $b = $g.Group[0]
        $code = if ($b.code) { $b.code } else { $b.status }
        $key = "<!-- key: $($g.Name) -->"
        $nFiles = @($g.Group.file | Sort-Object -Unique).Count
        if ($log.Contains($key)) {
            $log = $log.Replace($key, "$key`n- Seen again: $today, nTop $ver, $($g.Count) block(s) in $nFiles file(s)")
            $seen++
            continue
        }
        # block/variable names and values are quoted in every detail message: strip them, keep the mechanism
        $why = ($b.detail -replace '"[^"]*"', '"..."' -replace "'[^']*'", "'...'")
        if ($why.Length -gt 300) { $why = $why.Substring(0, 300) + '...' }
        $log += "`n## $today - $code - $($b.from -replace '<.*', '')`n$key`n" +
                "- **nTop:** $ver`n- **From:** ``$($b.from)```n- **To:** ``$($b.to)```n" +
                "- **Status / code:** $($b.status) / $code`n- **Where:** $($b.kind) block$(if ($b.scope -and $b.scope -ne 'notebook') { ' inside a custom block' })`n" +
                "- **Count:** $($g.Count) block(s) in $nFiles file(s)`n- **Why the skill stopped:** $why`n" +
                "- **Manual fix:** _pending: ask the user how they fixed it in the GUI_`n" +
                "- **Skill improvement idea:** _pending_`n"
        $new++
    }
    [IO.File]::WriteAllText($logPath, $log, (New-Object Text.UTF8Encoding($false)))
    if ($new -or $seen) { "Manual-fix log: $new new, $seen seen again -> $logPath" }
}
