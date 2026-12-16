# Command language

The model replies with **one desktop command per line**. Parser and validator
live in `scubadive/commands.py`; geometry helpers in `scubadive/geometry.py`;
execution in `scubadive/executor.py`.

Rules:

- `Start each command on its own line. release takes no arguments and clears all holds.`
- Blank lines, lines starting with `# `, and ``` fence lines are ignored.
- Replies over **8192 bytes** are rejected (`input exceeds 8192-byte limit`).
- An error stops the rest of the reply; all holds are released and the
  remaining commands get the message:
  `The rest of the affected reply was skipped. All held keys, modifiers, and mouse buttons were released.`
- Coordinates are picture points; picture = current screen size in points.
- Relative coordinates use explicit signs (`+`/`-`) on either coordinate.
- COLORS: names (`black white red green blue yellow orange purple pink gray
  grey brown cyan magenta clear`) or `#RRGGBB` / `#RRGGBBAA` (normalized to
  `#RRGGBBAA`).
- SPEED presets: `deliberate` (600 pt/s), `balanced` (1200), `fast` (3000),
  or a finite rate >= 1 pt/s.

## Pointer

| Command | Notes |
| --- | --- |
| `move X,Y [SPEED]` | Absolute; must be inside the picture |
| `move +DX,-DY [SPEED]` | Relative end position must stay on the display (`Mouse move must end within a display.`) |
| `click [left\|right\|middle] [single\|double\|triple] [X,Y]` | `X,Y` moves first |
| `down [left\|right\|middle]` | Hold a mouse button |
| `up [left\|right\|middle] [X,Y]` | Release; optional final point (moves first) |
| `drag X1,Y1 X2,Y2 ... [left\|right\|middle] [SPEED]` | Down at start, move through points, up |
| `scroll DY[,DX]` | Integer pixels (`Use scrollDY or scrollDY,DX with integer pixels.`) |

Timing: explicit SPEED → `distance/speed*1000` ms; speed > 3000 or preset
`fast` → immediate; presets otherwise logarithmic calibrated at 600 points
(`base * log1p(distance/600)/ln(2)`).

Plain **left single click** on a drawing: dismisses the annotation under the
pointer, returns `{"dismissed": [...], "message": "Dismissed annotation."}`
and does not click the OS.

Errors: `Mouse button is already held.`, `Mouse button is not held.`,
`Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`

## Keyboard

| Command | Notes |
| --- | --- |
| `press KEY [MILLISECONDS]` | `KEY` may be a `+` combo (`command+c`) |
| `hold KEY` / `hold left\|right\|middle` | Hold key, modifier, or mouse button (stays command name `hold`, `action="mouse"` for buttons) |
| `release` | No args; clears all holds |
| `text TEXT` | Literal text; needs released holds; >8192 bytes -> `Oversized text command.` |
| `hotkey KEY\|SYMBOLIC` | Combo press or symbolic hotkey |
| `symbolic SYMBOLIC` | Symbolic hotkey |

Symbolic hotkeys: `spotlight, spotlight_window, next_input_source,
previous_input_source, toggle_voice_over, focus_status_items,
toggle_dock_autohide, character_viewer, application_windows,
screenshot_region_to_clipboard, screenshot_region, screenshot_to_clipboard,
focus_application_window, decrease_contrast, increase_contrast,
toggle_zoom_smoothing, focus_next_control, toggle_full_keyboard_access,
focus_floating_window, focus_next_window, focus_menu_bar, focus_dock,
focus_toolbar, toggle_zoom, zoom_in, zoom_out, invert_screen, screenshot,
mission_control, show_desktop, look_up_word, space_left, space_right, help`.

Hold errors: `"<key> is already held. Use release before tapping it."`,
`Use release before text when any keys or modifiers are held.`,
`Use release before a symbolic hotkey when keys or mouse buttons are held.`,
`Symbolic hotkeys are disabled. Enable them in Scubadive Settings for the local Mac.`

## Timing / confirmation

| Command | Notes |
| --- | --- |
| `sleep` | No-op (`{"duration_ms": 0.0, "noop": true}`) |
| `sleep N` / `sleepN` / `sleepMilliseconds N` | Sleep N milliseconds |
| `wait TIMESTAMP` | Monotonic seconds; too large -> `The wait timestamp is too large.` |
| `confirm MILLISECONDS X,Y` | Local Mac only; sets a pending confirmation reviewed by the next `click` |
| `confirm cancel` | Dismiss pending confirmation |

`confirm` errors: `The confirm command requires the local Mac.`,
`Use release before confirm.`; parser error: `Use confirm MILLISECONDS X,Y with a positive duration.`
While a confirmation is pending, a `click` before the deadline returns
`{"confirmation": "pending"}`; after the deadline it moves to the confirm
point and clicks (`"completed"`).

## Screenshots

`screenshot`, `screenshotToClipboard`, `screenshotRegion X1,Y1,X2,Y2`,
`screenshotRegionToClipboard X1,Y1,X2,Y2`. Result detail includes
`index`, `bytes`, `display_id`, optional `region` / `to_clipboard`.

## Glass drawings

| Command | Syntax |
| --- | --- |
| platter | `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]` (nonempty rect, radius >= 0) |
| rect | `rect X1,Y1,X2,Y2 [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]` |
| line | `line X1,Y1,X2,Y2 [COLOR] [stroke COLOR] [width N] [id NAME]` (endpoints differ) |
| polyline | `polyline X1,Y1 X2,Y2 ... [COLOR] [stroke COLOR] [width N] [id NAME]` (>=2 distinct points) |
| circle | `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]` |
| arc | `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME]` |
| label | `label X,Y [COLOR] [style STYLE \| size N] [font "NAME"] [emphasized] [id NAME] : TEXT` |

STYLE: `largetitle, title1, title2, title3, headline, body, callout,
subheadline, footnote, caption1, caption2`. ID regex:
`[A-Za-z0-9][A-Za-z0-9._:-]{0,255}`. IDs are unique across desktop and
canvases; re-using an id on the same canvas updates the node, on another
canvas raises `... exists on both the desktop and a canvas. Use unique drawing IDs.`
`circle`/`arc` must fit inside the picture (`center ± radius`).
`clearAnnotations` (or `annotations.clear`) clears nodes and ink and returns
`User cleared desktop shapes, labels and ink. Tools reset. Start with absolute coordinates.`
`canvas.list` (or `canvasList`) returns up to 32 canvases.

## Ink

```
pen2..pen7 [COLOR] [SIZE|@N] down|move|up X,Y ...
text1 [COLOR] [SIZE] X,Y:TEXT
eraser move X,Y ...
selection copy | cut | paste [X,Y]
bg on [COLOR] | bg off | bg move|down|up [X,Y]
```

Sizes are `@1`..`@10000`. Selection errors: `Select ink before copying or
cutting.`, `Copy or cut ink on this display before pasting.` Strokes errors:
`Start with an absolute point.`, `Finish the current stroke before starting another.`

## Tasks / session

| Command | Effect |
| --- | --- |
| `task activate\|dismiss\|finish TASK_ID [reason]` | Returns detail `{action, task_id, reason}` |
| `hangup` / `stop` | Sets executor `stopped`; ends session loop |
| `inspect` | Returns pointer, held keys/modifiers/buttons, drawing count |

## Parse vs validate

- `parse_command(line)` -> `Command`; raises `CommandError` (e.g.
  `Expected a Scubadive app command.`, `Use move X,Y [SPEED].`).
- `validate_command(cmd, picture)` -> checks bounds; `None` picture skips.
- `parse_commands(text, picture=None, max_bytes=None)` strict; raises.
- `parse_reply(text, picture=None, max_bytes=8192)` lenient; returns
  `(commands, first_error)` and stops at the first bad line.
- `cli.cmd_parse --strict` uses the strict path; `--width/--height` enable
  picture validation.

See `reference-errors.md` for the exhaustive literal error list.
