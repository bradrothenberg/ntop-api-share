# GUI notes for capture.ps1

Read when a verb fails or before editing the script. Everything here was learned against a
live nTop; the verbs were exercised on a dev build in September 2026.

## Why clicks are synthesized

nTop is Qt. Qt's UIA bridge exposes standard widgets (menus, text buttons, tick boxes) and
barely exposes nTop's custom-painted ones. Patterns such as `Invoke`, `Toggle` and
`SelectionItem` are advertised on almost everything but usually do nothing: `Select()` on
a named-views row or search result marks the row without applying it. So the script clicks
at an element's own `BoundingRectangle`, which follows the widget when the layout moves.
Exceptions that genuinely work: the Capture Image tick boxes (`Toggle`) and the Outline
search box (`ValuePattern.SetValue`, the only name-addressable path into the notebook).

## Panels versus dialogs

- In-window panels and prompts (Named Views, Capture Image, Save Changes) are Qt
  `FramedWindow`s. Their descendants carry `FramedWindow: (<Name>)` in `AutomationId`,
  which is how `state` and `dismiss` find them. They are not top-level windows.
- Windows common dialogs (the Save Screenshot dialog) are the reverse: absent from the UIA
  tree, found with `FindWindow('#32770', title)` then `AutomationElement.FromHandle`.

## Per-verb notes

- **view**: rows are `0=Home 1=Top 2=Front 3=Right`, user views after. Never click the list
  container; it applies whichever row sits under its centre.
- **zoom**: Zoom To Fit exists in both viewport context menus. `Go to Selection` was a
  no-op when the block was selected from the notebook, so it is not wired up.
- **select**: pushes the name into the Outline search, then clicks the first result row.
  Object name only, substring match, nested blocks work.
- **isolate**: no `TogglePattern`; running it again re-isolates the current selection
  instead of restoring the scene.
- **capture**: the dialog commits the selected file-list item rather than the typed name,
  and that selection is sticky. So the script deletes any existing target first (avoids the
  overwrite prompt), focuses the filename edit and pastes the path (setting text via
  `WM_SETTEXT` is ignored), and matches the edit on class and id because `AutomationId` 1
  and 2 match list rows before buttons. Never click a row in that dialog. Don't accept it
  with `SendMessage(WM_COMMAND, IDOK)`: it is synchronous and stalled the caller for two
  minutes. The Export click is occasionally swallowed silently, so it retries exactly once.
- **Two context menus**: right-click on geometry gives Go to Selection / Isolate /
  Visibility / Transparency; on empty space gives Named Views / Capture Image / Select All
  Visible / Show Grid. The script tries several points because Zoom To Fit may move
  geometry under the usual corner. **Alt+G** toggles the grid and is not idempotent.

## Arbitrary cameras

Not supported here. The Named Views camera-JSON copy/paste hotkeys
(`Ctrl+Alt+Shift+C`/`V`) worked a few times and then stopped responding for the rest of the
session, so there is no `camera` verb. For an arbitrary camera, patch the file with
`ntop-view-state`.

## PowerShell gotchas

- `$pid` is a read-only automatic variable; `$w` collides with a typed `[int]$W` parameter.
- The comma operator binds tighter than arithmetic: `@($cx - 60, $cy - 60)` parses as
  `$cx - (60, $cy) - 60`. Parenthesise every term in a coordinate pair.
- `ShowWindow(SW_RESTORE)` un-maximizes a maximized window; check `IsIconic` first.
- Two nTops share the window class `nTopology::trb::MainComponent2`; disambiguate by process
  image path (`-ExePath`).
- Re-read the canvas rect every time; it changes when the Outline sidebar opens.
