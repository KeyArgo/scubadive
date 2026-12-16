# Reference: error strings

Every string literal passed to `raise` in the package, grouped by
module, with line numbers. These are the user-visible error strings
that the executor, parser, drawing store, protocol, and model layers
produce; tests assert many of them verbatim.

## `skydive.codec`

- L38: `Skydive audio requires 48 kHz stereo PCM.`
- L48: `ffmpeg is required for Opus encoding`
- L68: `ffmpeg is required for Opus decoding`

## `skydive.commands`

- L157: `Invalid quoting: {exc}`
- L164: `Invalid {what} {text!r}.`
- L168: `Invalid {what} {text!r}.`
- L173: `Missing {what}.`
- L180: `Choose left, right, or middle for a mouse button.`
- L186: `Duration must be a finite, non-negative number of milliseconds.`
- L190: `Duration must be a finite, non-negative number of milliseconds.`
- L192: `Duration must be a finite, non-negative number of milliseconds.`
- L202: `Use move X,Y [SPEED].`
- L206: `Use move X,Y with two finite coordinates. Absolute coordinates must be within the picture.`
- L212: `Move speed must be finite and at least 1 desktop point per second.`
- L234: `Unexpected click argument {t!r}.`
- L254: `For remote drags, hold the mouse button, move through intermediate waypoints, then release.`
- L257: `Use drag X1,Y1 X2,Y2 [left|right|middle].`
- L264: `Use scrollDY or scrollDY,DX with integer pixels.`
- L270: `Use scrollDY or scrollDY,DX with integer pixels.`
- L277: `Use scrollDY or scrollDY,DX with integer pixels.`
- L279: `Use scrollDY or scrollDY,DX with integer pixels.`
- L288: `Missing key.`
- L297: `Use press KEY [MILLISECONDS].`
- L305: `Unexpected press argument {toks[i]!r}.`
- L312: `Use hold KEY or hold left|right|middle.`
- L356: `Use {name} TEXT.`
- L371: `Duration must be a finite, non-negative number of milliseconds.`
- L378: `Duration must be a finite, non-negative number of milliseconds.`
- L380: `Duration must be a finite, non-negative number of milliseconds.`
- L382: `Use sleep or sleepMILLISECONDS.`
- L386: `Duration must be a finite, non-negative number of milliseconds.`
- L388: `Duration must be a finite, non-negative number of milliseconds.`
- L394: `Use sleep or sleepMILLISECONDS.`
- L401: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L405: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L407: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L409: `The wait timestamp is too large.`
- L417: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L421: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L423: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L427: `Use confirm MILLISECONDS X,Y with absolute picture coordinates.`
- L435: `Use {name} X1,Y1,X2,Y2.`
- L438: `Use {name} X1,Y1,X2,Y2.`
- L442: `Use {name} X1,Y1,X2,Y2.`
- L449: `release takes no arguments and clears all holds.`
- L463: `Missing tint color.`
- L467: `Invalid color {tail[i + 1]!r}.`
- L471: `radius is nonnegative.`
- L475: `radius is nonnegative.`
- L477: `radius is nonnegative.`
- L481: `Missing drawing id.`
- L485: `Invalid drawing id {tail[i + 1]!r}.`
- L489: `Missing {t} color.`
- L493: `Invalid color {tail[i + 1]!r}.`
- L498: `Width and size must be positive finite numbers.`
- L502: `Width and size must be positive finite numbers.`
- L504: `Width and size must be positive finite numbers.`
- L509: `Missing text style.`
- L519: `Width and size must be positive finite numbers.`
- L523: `Width and size must be positive finite numbers.`
- L525: `Width and size must be positive finite numbers.`
- L530: `Missing font name.`
- L537: `Unknown drawing option {t!r}.`
- L546: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L549: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L553: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L555: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L580: `label X,Y ... : TEXT requires a coordinate pair.`
- L592: `Invalid color {t!r}.`
- L595: `Unknown label option {t!r}.`
- L600: `polyline X1,Y1 X2,Y2 ... [COLOR] [stroke COLOR] [width N] [id NAME]; at least two different points.`
- L606: `polyline X1,Y1 X2,Y2 ... [COLOR] [stroke COLOR] [width N] [id NAME]; at least two different points.`
- L616: `Unknown drawing command.`
- L620: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L623: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L627: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L629: `Coordinates and circle radius must be inside the picture.`
- L643: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L646: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L650: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L652: `Coordinates and circle radius must be inside the picture.`
- L678: `Invalid {name} coordinates.`
- L680: `line X1,Y1,X2,Y2 [COLOR] [stroke COLOR] [width N] [id NAME]; different endpoints inside the picture.`
- L682: `rect X1,Y1,X2,Y2 [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]; nonempty top-left to bottom-right inside the picture.`
- L693: `Unknown drawing command.`
- L709: `Unknown ink tool.`
- L714: `Use text1 [COLOR] [SIZE] X,Y:TEXT. Only text1 accepts text.`
- L717: `Start a label with X,Y:TEXT.`
- L721: `Start a label with X,Y:TEXT.`
- L725: `Start a label with X,Y:TEXT.`
- L732: `Use @1 to @10000 on pens, bg or erase.`
- L742: `Unexpected ink token {t!r}.`
- L744: `Unexpected ink token {t!r}.`
- L757: `Use @1 to @10000 on pens, bg or erase.`
- L776: `Unknown ink command {t!r}.`
- L779: `Use bg on [COLOR] or bg off for text backgrounds. Marker actions are move, down and up.`
- L781: `Use bg move [@SPEED] X,Y. Set color and width with bg down.`
- L785: `Use selection copy, selection cut or selection paste [X,Y].`
- L787: `Unknown ink tool.`
- L791: `Start with an absolute point.`
- L795: `Unknown ink tool.`
- L797: `Start with an absolute point.`
- L809: `Expected a Skydive app command.`
- L835: `Use text TEXT.`
- L863: `Use task activate|dismiss|finish TASK_ID.`
- L872: `Unknown symbolic hotkey.`
- L876: `Missing hotkey.`
- L886: `Expected a Skydive app command.`
- L903: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L907: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L910: `Use confirm MILLISECONDS X,Y with absolute picture coordinates.`
- L914: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L918: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L922: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L925: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L929: `Coordinates and circle radius must be inside the picture.`
- L948: `input exceeds 8192-byte limit`

## `skydive.config`

- L112: `unknown model {wanted!r}`

## `skydive.drawings`

- L160: `Canvas list exceeds 32 entries.`
- L201: `Unknown canvas {canvas_id!r}.`
- L210: `Unsupported drawing command {name!r}.`
- L217: `{cmd.id} exists on both the desktop and a canvas. Use unique drawing IDs.`
- L301: `Use bg on [COLOR] or bg off for text backgrounds. Marker actions are move, down and up.`
- L312: `Use bg move [@SPEED] X,Y. Set color and width with bg down.`
- L319: `Select ink before copying or cutting.`
- L323: `Select ink before copying or cutting.`
- L331: `Copy or cut ink on this display before pasting.`
- L348: `Start with an absolute point.`
- L359: `Finish the current stroke before starting another.`
- L364: `Start with an absolute point.`
- L370: `Start with an absolute point.`
- L383: `Unknown ink command {action!r}.`

## `skydive.executor`

- L131: `Skipped command without a current display picture.`
- L141: `Unsupported Skydive command {cmd.name}.`
- L210: `Mouse move must end within a display.`
- L211: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L262: `Mouse button is already held.`
- L284: `Mouse button is already held.`
- L291: `Mouse button is not held.`
- L320: `{key} is unavailable in the current keyboard layout. Use text for literal text.`
- L325: `{name} is already held. Use release before tapping it.`
- L327: `{name} is already held. Use release before tapping it.`
- L329: `{key} is already held. Use release before tapping it.`
- L331: `{key} is already held. Use release before tapping it.`
- L346: `{key} is already held. Use release before tapping it.`
- L349: `{name} is already held. Use release before tapping it.`
- L367: `Use release before text when any keys or modifiers are held.`
- L369: `Oversized text command.`
- L371: `The remote keyboard layout is not available for text. Use text for literal characters.`
- L377: `Symbolic hotkeys are disabled. Enable them in Skydive Settings for the local Mac.`
- L379: `Use release before a symbolic hotkey when keys or mouse buttons are held.`
- L409: `The confirm command requires the local Mac.`
- L411: `Use release before confirm.`

## `skydive.geometry`

- L52: `unknown color {token!r}`
- L60: `invalid drawing id {token!r}`
- L82: `invalid speed {token!r}`
- L89: `invalid number {token!r}`
- L95: `invalid {what} {token!r}`
- L108: `expected X,Y, got {token!r}`
- L113: `invalid relative coordinates {token!r}`

## `skydive.models`

- L149: `model HTTP {exc.code}: {detail}`
- L151: `model connection failed: {exc.reason}`
- L155: `unexpected model response: {payload!r}`
- L167: `command model has no command`
- L190: `command model failed: {exc}`
- L192: `command model exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')[:500]}`
- L207: `script model has no callable`
- L230: `unknown model {model_id!r}`
- L244: `unknown model provider {spec.provider!r}`

## `skydive.platforms.__init__`

- L72: `unknown platform {name!r}`

## `skydive.platforms.linux`

- L238: `key {key!r} is unavailable in the current keyboard layout. Use text for literal text.`

## `skydive.platforms.macos`

- L231: `key {key!r} is unavailable in the current keyboard layout. Use text for literal text.`

## `skydive.platforms.wsl`

- L200: `key {key!r} is unavailable in the current keyboard layout. Use text for literal text.`

## `skydive.protocol`

- L82: `oversized`
- L86: `invalid_json`
- L88: `oversized`
- L92: `invalid_json`
- L94: `invalid_event`
- L134: `invalid_event`

## `skydive.session`

- L140: `Skydive session closed.`

## `skydive.store`

- L223: `Invalid task ID {task_id}.`
- L239: `Invalid task ID {task_id}.`
- L250: `Invalid task ID {task_id}.`

## Constant tables and limits

| Constant | Value |
| --- | --- |
| `geometry.SPEED_PRESETS` | `deliberate, balanced, fast` |
| `commands.TEXT_STYLES` | `largetitle, title1, title2, title3, headline, body, callout, subheadline, footnote, caption1, caption2` |
| `commands.SYMBOLIC_HOTKEYS` | `spotlight, spotlight_window, next_input_source, previous_input_source, toggle_voice_over, focus_status_items, toggle_dock_autohide, character_viewer, application_windows, screenshot_region_to_clipboard, screenshot_region, screenshot_to_clipboard, focus_application_window, decrease_contrast, increase_contrast, toggle_zoom_smoothing, focus_next_control, toggle_full_keyboard_access, focus_floating...` |
| `commands.MOUSE_BUTTONS` | `left, right, middle` |
| `commands.INK_TOOLS` | `pen2, pen3, pen4, pen5, pen6, pen7, selection, text1, eraser` |
| `drawings.MAX_CANVASES` | `32` |
| `protocol.MAX_EVENT_BYTES` | `65536` |
