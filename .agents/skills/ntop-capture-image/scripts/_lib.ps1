<#
  UIA + user32 plumbing behind capture.ps1. Dot-source it; nothing here prints.

  nTop is Qt: standard widgets (menus, text buttons, the Capture Image tick boxes)
  are reachable through UI Automation, custom-painted ones are not, so clicks are
  synthesized at an element's own BoundingRectangle. See ../references/gui-notes.md.
#>

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
Add-Type -Namespace NtopGui -Name Win -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(System.IntPtr h);
[DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern bool ShowWindow(System.IntPtr h, int cmd);
[DllImport("user32.dll")] public static extern bool IsIconic(System.IntPtr h);
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr h, out uint pid);
[DllImport("user32.dll", SetLastError=true, CharSet=CharSet.Auto)] public static extern System.IntPtr FindWindow(string cls, string name);
[DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(System.IntPtr h, System.Text.StringBuilder s, int n);
[DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, int e);
'@ -ErrorAction SilentlyContinue

$script:AE = [System.Windows.Automation.AutomationElement]
$script:TS = [System.Windows.Automation.TreeScope]
$script:TrueCond = [System.Windows.Automation.Condition]::TrueCondition

function New-Cond($prop, $val) { New-Object System.Windows.Automation.PropertyCondition($prop, $val) }
function New-And($a, $b) { New-Object System.Windows.Automation.AndCondition($a, $b) }
function Cond-Name($v) { New-Cond $script:AE::NameProperty $v }
function Cond-Class($v) { New-Cond $script:AE::ClassNameProperty $v }

# --- windows --------------------------------------------------------------

# Two nTops can run at once (default install + a dev build) sharing a window
# class, so -ExePath picks the instance by process image path.
function Get-NtopWindow {
  param([string]$ExePath = '')
  $all = $script:AE::RootElement.FindAll($script:TS::Children, (Cond-Class 'nTopology::trb::MainComponent2'))
  if ($all.Count -eq 0) { throw 'No nTop main window found. Is nTop running?' }
  foreach ($w in $all) {
    if (-not $ExePath) { return $w }
    # NB: $pid is a read-only automatic variable in PowerShell -- don't reuse it.
    $winPid = 0
    [void][NtopGui.Win]::GetWindowThreadProcessId([IntPtr]$w.Current.NativeWindowHandle, [ref]$winPid)
    $p = Get-Process -Id $winPid -ErrorAction SilentlyContinue
    if ($p -and $p.Path -eq $ExePath) { return $w }
  }
  throw "No nTop window matched ExePath '$ExePath'."
}

function Focus-Window {
  param($Element, [int]$SettleMs = 500)
  $h = [IntPtr]$Element.Current.NativeWindowHandle
  # Only un-minimize. An unconditional SW_RESTORE un-maximizes a maximized
  # window and resizes the user's layout out from under them.
  if ([NtopGui.Win]::IsIconic($h)) { [void][NtopGui.Win]::ShowWindow($h, 9) }
  [void][NtopGui.Win]::SetForegroundWindow($h)
  Start-Sleep -Milliseconds $SettleMs
}

function Get-ForegroundTitle {
  $h = [NtopGui.Win]::GetForegroundWindow()
  $sb = New-Object System.Text.StringBuilder 512
  [void][NtopGui.Win]::GetWindowTextW($h, $sb, 512)
  return @{ Handle = $h; Title = $sb.ToString() }
}

# --- clicking -------------------------------------------------------------

# Qt reports Invoke/Toggle on almost every widget but only wires some of them
# up. A synthesized click at the element's own BoundingRectangle is what fires
# custom-painted controls. That is not blind coordinate clicking -- UIA supplies
# the rectangle, so the click follows the widget when the layout moves.
function Invoke-ClickPoint {
  param([int]$X, [int]$Y, [ValidateSet('left', 'right')][string]$Button = 'left', [switch]$KeepCursor)
  $orig = [System.Windows.Forms.Cursor]::Position
  [System.Windows.Forms.Cursor]::Position = New-Object System.Drawing.Point($X, $Y)
  Start-Sleep -Milliseconds 150
  if ($Button -eq 'left') { $down = 0x0002; $up = 0x0004 } else { $down = 0x0008; $up = 0x0010 }
  [NtopGui.Win]::mouse_event($down, 0, 0, 0, 0)
  Start-Sleep -Milliseconds 80
  [NtopGui.Win]::mouse_event($up, 0, 0, 0, 0)
  Start-Sleep -Milliseconds 250
  if (-not $KeepCursor) { [System.Windows.Forms.Cursor]::Position = $orig }
}

function Invoke-ClickElement {
  param($Element, [ValidateSet('left', 'right')][string]$Button = 'left', [switch]$KeepCursor)
  $r = $Element.Current.BoundingRectangle
  Invoke-ClickPoint ([int]($r.X + $r.Width / 2)) ([int]($r.Y + $r.Height / 2)) $Button -KeepCursor:$KeepCursor
}

function Find-ByAutomationId {
  param($Root, [string]$Id)
  $hit = $Root.FindFirst($script:TS::Descendants, (New-Cond $script:AE::AutomationIdProperty $Id))
  if ($hit) { return $hit }
  foreach ($e in $Root.FindAll($script:TS::Descendants, $script:TrueCond)) {
    if ($e.Current.AutomationId -match [regex]::Escape($Id)) { return $e }
  }
  return $null
}

function Get-Canvas($win) {
  $c = Find-ByAutomationId $win 'CentralWidget.Canvas'
  if (-not $c) { throw 'Viewport canvas not found.' }
  return $c
}

# --- framed windows: panels and modals ------------------------------------

# Every in-window panel and modal nTop puts up -- Named Views, Capture Image,
# Save Changes -- is a Qt FramedWindow whose descendants all carry
# "FramedWindow: (<Name>)" in their AutomationId. That one pattern enumerates
# the lot, by name, with their buttons. It matters because these are NOT
# top-level windows: FindWindow, EnumWindows and a scan of the UIA root's
# children all miss them, while a modal one silently swallows every hotkey,
# click and Python Console send. An invisible modal is the single most likely
# reason an nTop automation step "did nothing".
function Get-FramedWindows($win) {
  $frames = [ordered]@{}
  foreach ($e in $win.FindAll($script:TS::Descendants, $script:TrueCond)) {
    if ($e.Current.AutomationId -match 'FramedWindow: \(([^)]+)\)') {
      $n = $Matches[1]
      if (-not $frames.Contains($n)) { $frames[$n] = @() }
      if ($e.Current.ClassName -eq 'QPushButton' -and $e.Current.Name) {
        if ($frames[$n] -notcontains $e.Current.Name) { $frames[$n] += $e.Current.Name }
      }
    }
  }
  return $frames
}

function Find-FramedButton($win, [string]$Name) {
  return $win.FindFirst($script:TS::Descendants, (New-And (Cond-Name $Name) (Cond-Class 'QPushButton')))
}

function Find-FramedTick($win, [string]$Name) {
  return $win.FindFirst($script:TS::Descendants, (New-And (Cond-Name $Name) (Cond-Class 'nTopology::iris::TickBox')))
}

# Closes the Named Views panel if it is up, and says whether it did. Named
# Views blocks nothing, but it sits over the middle of the viewport -- so a
# `view` followed by a capture renders the panel unless this runs.
function Close-NamedViews($win) {
  $frames = Get-FramedWindows $win
  if (-not $frames.Contains('Named Views')) { return $false }
  if ($frames['Named Views'] -notcontains 'Close') { return $false }
  $btn = Find-FramedButton $win 'Close'
  if (-not $btn) { return $false }
  Invoke-ClickElement $btn 'left'
  Start-Sleep -Milliseconds 600
  return $true
}

# Clears whichever blocking prompt is up. Returns the name of what it dismissed.
# Ctrl+N on a dirty notebook is the common one; the button choice discards work
# on purpose, which is why only the callers that mean it pass -Discard.
function Clear-Modal($win, [int]$TimeoutMs = 1500, [switch]$Discard) {
  $preferred = if ($Discard) { @("Don't Save", 'Cancel', 'Close') } else { @('Cancel', 'Close') }
  $deadline = (Get-Date).AddMilliseconds($TimeoutMs)
  while ((Get-Date) -lt $deadline) {
    $frames = Get-FramedWindows $win
    foreach ($name in $frames.Keys) {
      foreach ($b in $preferred) {
        if ($frames[$name] -contains $b) {
          $btn = Find-FramedButton $win $b
          if ($btn) { Invoke-ClickElement $btn 'left'; Start-Sleep -Milliseconds 1200; return "$name -> $b" }
        }
      }
    }
    Start-Sleep -Milliseconds 250
  }
  return ''
}

# --- menus ----------------------------------------------------------------

# Qt parents popped-up QMenus to the desktop, not to the main window.
function Get-OpenMenus {
  return $script:AE::RootElement.FindAll($script:TS::Children, (Cond-Class 'QMenu'))
}

function Close-Menus {
  if ((Get-OpenMenus).Count -gt 0) {
    [System.Windows.Forms.SendKeys]::SendWait('{ESC}')
    Start-Sleep -Milliseconds 400
  }
}

# There are two viewport context menus. Right-clicking ON geometry gives Go to
# Selection / Isolate / Visibility; right-clicking EMPTY space gives Named Views
# / Capture Image / Select All Visible / Show Grid. Zoom To Fit is in both.
# Which one you get depends on where the click lands, and after a Zoom To Fit
# the geometry may well have moved under your favourite corner -- so try
# several points rather than trusting one.
function Invoke-ViewportMenuItem($win, [string]$ItemName, [switch]$OnGeometry) {
  $r = (Get-Canvas $win).Current.BoundingRectangle
  $cx = [int]($r.X + $r.Width / 2); $cy = [int]($r.Y + $r.Height / 2)
  $points = if ($OnGeometry) {
    # Centre first, then a little off it -- a body with a hole or a concave
    # profile can leave the exact centre showing background.
    # Parenthesise every term: PowerShell's comma binds TIGHTER than -, so a
    # bare @($cx - 60, $cy - 60) parses as $cx - (60, $cy) - 60.
    @(@($cx, $cy), @(($cx - 60), ($cy - 60)), @(($cx + 60), ($cy + 60)))
  } else {
    @(
      @([int]($r.X + 60), [int]($r.Y + 60)),
      @([int]($r.X + $r.Width - 60), [int]($r.Y + 60)),
      @([int]($r.X + 60), [int]($r.Y + $r.Height - 60)),
      @([int]($r.X + $r.Width - 60), [int]($r.Y + $r.Height - 60))
    )
  }
  foreach ($p in $points) {
    Invoke-ClickPoint $p[0] $p[1] 'right' -KeepCursor
    # Poll rather than sleeping a fixed beat. The menu can be slow to appear
    # when the camera is still settling from a Zoom To Fit, and a fixed wait
    # made `zoom isolate` fail intermittently while `isolate` alone passed.
    $menus = @()
    $deadline = (Get-Date).AddMilliseconds(2500)
    while ((Get-Date) -lt $deadline) {
      $menus = Get-OpenMenus
      if ($menus.Count -gt 0) { break }
      Start-Sleep -Milliseconds 150
    }
    if ($menus.Count -gt 0) {
      $item = $menus[0].FindFirst($script:TS::Descendants, (Cond-Name $ItemName))
      if ($item) { Invoke-ClickElement $item 'left'; Start-Sleep -Milliseconds 900; return $true }
      [System.Windows.Forms.SendKeys]::SendWait('{ESC}')
      Start-Sleep -Milliseconds 400
    }
  }
  throw "'$ItemName' not in the viewport context menu at any tried point."
}
