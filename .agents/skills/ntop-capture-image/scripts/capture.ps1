<#
  Frame and capture nTop's viewport from outside, one call per task.

    capture.ps1 state
    capture.ps1 view front zoom capture front.png
    capture.ps1 select Torus_0 zoom capture closeup.png

  Verbs chain: they run left to right in one process, sharing one UI Automation
  connection and one nTop focus grab. A failure stops the chain.

  Scope is the view and image export only. Building or editing the notebook is the
  Notebook API's job.

  Run with no verbs for the verb list.
#>
param(
  [Parameter(Position = 0, ValueFromRemainingArguments = $true)][string[]]$Verbs,

  # Two nTops can run at once sharing a window class. Pass the exe path to pick
  # one; omitted, the first nTop window found is used.
  [string]$ExePath = ''
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\_lib.ps1"

# Arity is {verb = max args}. An optional arg is only consumed when the next
# token is not itself a verb, so `zoom capture` reads as two verbs.
$ARITY = [ordered]@{
  'state' = 0; 'view' = 1; 'zoom' = 0; 'select' = 1; 'isolate' = 0
  'capture' = 1; 'dismiss' = 0
}
$VIEW_ROWS = @{ 'home' = 0; 'top' = 1; 'front' = 2; 'right' = 3 }

if (-not $Verbs -or $Verbs.Count -eq 0) {
  Write-Host @'
capture.ps1 <verb> [arg] ... -- verbs chain left to right in one process.

  state              what nTop is doing right now: foreground, open panels and
                     prompts by name, popup menus, save dialogs, canvas rect.
                     Run this FIRST whenever a step silently did nothing.
  view <name|N>      named view: home | top | front | right, or a row index
  zoom               Zoom To Fit (frames the selection if a block is selected)
  select <name>      select a block by object name via the Outline search
  isolate            isolate the selection (one-way -- see SKILL.md)
  capture [out.png]  nTop's own render export, gimbals off (full render res)
  dismiss            close whatever panel or prompt is open

Options: -ExePath <path>
'@
  exit 0
}

# --- parse ----------------------------------------------------------------

$plan = @()
$i = 0
while ($i -lt $Verbs.Count) {
  $v = $Verbs[$i].ToLower()
  if (-not $ARITY.Contains($v)) { Write-Host "Unknown verb '$($Verbs[$i])'. Run with no arguments for the list."; exit 2 }
  $args_ = @()
  $want = $ARITY[$v]
  $i++
  while ($args_.Count -lt $want -and $i -lt $Verbs.Count -and -not $ARITY.Contains($Verbs[$i].ToLower())) {
    $args_ += $Verbs[$i]; $i++
  }
  $plan += , @{ Verb = $v; Args = $args_ }
}

$win = Get-NtopWindow -ExePath $ExePath
# Everything except `state` sends a click or keystroke and needs nTop in front.
$needsFocus = @($plan | Where-Object { $_.Verb -ne 'state' }).Count -gt 0
if ($needsFocus) { Focus-Window $win 600 }

function Out-Line([string]$Verb, [string]$Msg) { Write-Host ("{0,-12} {1}" -f $Verb, $Msg) }
function Default-Path([string]$Given, [string]$Stem) {
  if ($Given) { return [System.IO.Path]::GetFullPath($Given) }
  return Join-Path (Get-Location) ("{0}_{1}.png" -f $Stem, (Get-Date -Format 'HHmmss'))
}

# --- verbs ----------------------------------------------------------------

function Do-State {
  $fg = Get-ForegroundTitle
  $isNtop = $fg.Handle -eq [IntPtr]$win.Current.NativeWindowHandle
  Out-Line 'ntop' ("hwnd={0} '{1}'" -f $win.Current.NativeWindowHandle, $win.Current.Name.Trim())
  Out-Line 'foreground' $(if ($isNtop) { 'nTop' } else { "NOT nTop -- '$($fg.Title)' is on top" })

  $frames = Get-FramedWindows $win
  if ($frames.Count -eq 0) {
    Out-Line 'panels' 'none'
  } else {
    # Named Views and Capture Image sit alongside the viewport and block
    # nothing. Anything else is a prompt until proven otherwise, and a prompt
    # swallows every hotkey and click while it is up.
    $benign = @('Named Views', 'Capture Image')
    foreach ($k in $frames.Keys) {
      $b = if ($frames[$k].Count) { '[' + ($frames[$k] -join ' | ') + ']' } else { '' }
      $tag = if ($k -in $benign) { '' } else { '  <- BLOCKING' }
      Out-Line 'panel' "$k $b$tag"
    }
    if (@($frames.Keys | Where-Object { $_ -notin $benign }).Count -gt 0) {
      Out-Line '' 'a prompt swallows hotkeys and clicks -- clear it before anything else'
    }
  }

  $menus = Get-OpenMenus
  if ($menus.Count -gt 0) {
    $names = @($menus[0].FindAll($script:TS::Descendants, $script:TrueCond) |
      ForEach-Object { $_.Current.Name } | Where-Object { $_ } | Select-Object -First 8)
    Out-Line 'menu' ("OPEN: " + ($names -join ', '))
  } else { Out-Line 'menu' 'none' }

  # Common dialogs are the mirror image of FramedWindows: not in the UIA tree at
  # all, so they need a window-handle lookup.
  $dlg = ''
  foreach ($t in @('Save Screenshot', 'Open', 'Save As')) {
    if ([NtopGui.Win]::FindWindow('#32770', $t) -ne [IntPtr]::Zero) { $dlg += "$t " }
  }
  Out-Line 'dialog' $(if ($dlg) { "OPEN: $dlg" } else { 'none' })

  $r = (Get-Canvas $win).Current.BoundingRectangle
  Out-Line 'canvas' ("{0},{1} {2}x{3}" -f [int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height)
}

# nTop's own render export: no UI chrome, full render resolution.
function Do-Capture([string]$Path) {
  $p = Default-Path $Path 'capture'
  if (Test-Path $p) { Remove-Item $p -Force }   # dodges the "Confirm Save As" prompt

  if (-not (Find-FramedButton $win 'Export')) { [void](Invoke-ViewportMenuItem $win 'Capture Image...') }
  if (-not (Find-FramedButton $win 'Export')) { throw 'Capture Image panel did not open.' }

  # These TickBoxes are the exception to Qt's dead patterns -- Toggle works and
  # the state reads back, so an already-unticked box is left alone.
  foreach ($t in @('Show Gimbals', 'Show Selection Highlight')) {
    $tick = Find-FramedTick $win $t
    if ($tick) {
      $tp = $tick.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern)
      if ($tp.Current.ToggleState -eq 'On') { $tp.Toggle(); Start-Sleep -Milliseconds 400 }
    }
  }

  # The Export click is occasionally swallowed with no dialog and no error. One
  # retry only -- more just stacks save dialogs that each need escaping.
  $h = [IntPtr]::Zero
  for ($try = 1; $try -le 2 -and $h -eq [IntPtr]::Zero; $try++) {
    Invoke-ClickElement (Find-FramedButton $win 'Export') 'left'
    $deadline = (Get-Date).AddSeconds(6)
    while ((Get-Date) -lt $deadline -and $h -eq [IntPtr]::Zero) {
      $h = [NtopGui.Win]::FindWindow('#32770', 'Save Screenshot')
      if ($h -eq [IntPtr]::Zero) { Start-Sleep -Milliseconds 250 }
    }
  }
  if ($h -eq [IntPtr]::Zero) { throw 'Save Screenshot dialog never appeared.' }

  [void][NtopGui.Win]::SetForegroundWindow($h)
  Start-Sleep -Milliseconds 800
  $dlg = $script:AE::FromHandle($h)
  # AutomationId is not unique in here: ids 1 and 2 match file-list rows before
  # they match the buttons. Match the filename edit on ClassName and id together.
  $edit = $dlg.FindFirst($script:TS::Descendants, (New-And (Cond-Class 'Edit') (New-Cond $script:AE::AutomationIdProperty '1001')))
  if (-not $edit) { throw 'Filename edit not found in the save dialog.' }
  # Focus the edit and paste. WM_SETTEXT sets the visible text but the dialog
  # commits the file-list selection instead -- so never click a row in here.
  Invoke-ClickElement $edit 'left' -KeepCursor
  Start-Sleep -Milliseconds 500
  [System.Windows.Forms.SendKeys]::SendWait('^a')
  Set-Clipboard -Value $p
  [System.Windows.Forms.SendKeys]::SendWait('^v')
  Start-Sleep -Milliseconds 700
  [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')

  $deadline = (Get-Date).AddSeconds(20)
  while ((Get-Date) -lt $deadline) {
    if ((Test-Path $p) -and ([NtopGui.Win]::FindWindow('#32770', 'Save Screenshot') -eq [IntPtr]::Zero)) { break }
    Start-Sleep -Milliseconds 400
  }
  if (-not (Test-Path $p)) { throw "No file written at $p." }
  $img = [System.Drawing.Image]::FromFile($p)
  $dims = '{0}x{1}' -f $img.Width, $img.Height
  $img.Dispose()
  Out-Line 'capture' "$p  $dims"
}

function Get-NamedViewsList {
  $list = $win.FindFirst($script:TS::Descendants, (Cond-Class 'nTopology::theik::NamedViewsList2'))
  if (-not $list) {
    [void](Invoke-ViewportMenuItem $win 'Named Views...')
    $list = $win.FindFirst($script:TS::Descendants, (Cond-Class 'nTopology::theik::NamedViewsList2'))
  }
  if (-not $list) { throw 'Named Views list not found after opening the panel.' }
  return $list
}

function Do-View([string]$Which) {
  if (-not $Which) { throw 'view needs a name (home|top|front|right) or a row index.' }
  $key = $Which.ToLower()
  $row = if ($VIEW_ROWS.ContainsKey($key)) { $VIEW_ROWS[$key] } elseif ($Which -match '^\d+$') { [int]$Which } else {
    throw "Unknown view '$Which'. Use home|top|front|right or a row index."
  }
  $list = Get-NamedViewsList
  $items = $list.FindAll($script:TS::Children, $script:TrueCond)
  if ($items.Count -le $row) { throw "Named Views has $($items.Count) rows; wanted row $row." }
  # Rows have no accessible name, and SelectionItemPattern.Select() marks a row
  # without applying the view -- so click it. Never click the list container
  # itself: that lands on whatever row sits under its centre point.
  Invoke-ClickElement $items[$row] 'left'
  Start-Sleep -Milliseconds 1000
  # The panel stays up after the view is applied, sitting over the middle of
  # the viewport, so close it before any capture.
  $closed = Close-NamedViews $win
  Out-Line 'view' "$Which (row $row)$(if ($closed) { '; panel closed' })"
}

function Do-Zoom {
  [void](Invoke-ViewportMenuItem $win 'Zoom To Fit')
  Start-Sleep -Milliseconds 700   # let the camera finish moving before the next verb
  # NB: with a block selected this frames the SELECTION, not the whole scene.
  Out-Line 'zoom' 'zoom to fit'
}

# The block tree exposes no names. The Outline sidebar's search box does, and it
# is a writable ValuePattern -- the only name-addressable path into the notebook.
function Get-SearchResults([string]$Query) {
  if (-not $win.FindFirst($script:TS::Descendants, (Cond-Class 'nTopology::trb::NotebookOutlineView'))) {
    [System.Windows.Forms.SendKeys]::SendWait('^f')
    Start-Sleep -Milliseconds 900
  }
  $search = Find-ByAutomationId $win 'SearchBar.nTopology::iris::SingleLineEditor.nTopology::iris::InnerEditor'
  if (-not $search) { throw 'Outline search box not found (Ctrl+F did not open the sidebar).' }
  $vp = $null
  [void]$search.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$vp)
  $vp.SetValue($Query)
  Start-Sleep -Milliseconds 1300
  # Filtering swaps NotebookOutlineView out for NotebookSearchView, whose row 0
  # is a "Search Results:" header; the matches follow, in notebook order.
  $tree = Find-ByAutomationId $win 'NotebookSearchView'
  if (-not $tree) { return @() }
  $rows = @($tree.FindAll($script:TS::Children, $script:TrueCond))
  if ($rows.Count -le 1) { return @() }
  return $rows[1..($rows.Count - 1)]
}

function Do-Select([string]$Name) {
  if (-not $Name) { throw 'select needs a block name.' }
  $rows = Get-SearchResults $Name
  if ($rows.Count -eq 0) { throw "No block matched '$Name'." }
  Invoke-ClickElement $rows[0] 'left'
  Start-Sleep -Milliseconds 600
  # Search is a substring match, so say when the name was ambiguous.
  $note = if ($rows.Count -gt 1) { " (WARNING: $($rows.Count) matches, took the first)" } else { '' }
  Out-Line 'select' "$Name$note"
}

function Do-Isolate {
  [void](Invoke-ViewportMenuItem $win 'Isolate' -OnGeometry)
  Out-Line 'isolate' 'isolated (one-way -- reopen the file to restore everything)'
}

function Do-Dismiss {
  Close-Menus
  $what = Clear-Modal $win 1500
  Out-Line 'dismiss' $(if ($what) { $what } else { 'nothing open' })
}

# --- run ------------------------------------------------------------------

$failed = 0
foreach ($step in $plan) {
  try {
    switch ($step.Verb) {
      'state' { Do-State }
      'view' { Do-View $step.Args[0] }
      'zoom' { Do-Zoom }
      'select' { Do-Select $step.Args[0] }
      'isolate' { Do-Isolate }
      'capture' { Do-Capture $step.Args[0] }
      'dismiss' { Do-Dismiss }
    }
  } catch {
    $failed++
    Out-Line $step.Verb "FAILED: $($_.Exception.Message)"
    # Almost always an invisible modal or a stray popup. Say so rather than
    # leaving the caller to rediscover it.
    $frames = Get-FramedWindows $win
    if ($frames.Count -gt 0) { Out-Line '' ("open panels: " + (($frames.Keys) -join ', ') + " -- try `dismiss` first") }
    break
  }
}

exit $(if ($failed) { 1 } else { 0 })
