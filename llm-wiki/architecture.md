# Architecture

Clean-room module map for `scubadive/`. Every module is stdlib-only.

## Module graph

```
                       ┌───────────────┐
   config.py ─────────▶│   models.py   │◀── ModelSpec providers
   (ModelSpec,         └───────┬───────┘
    Config)                    │ ChatMessage / complete()
                               ▼
   prompts.py ─────────▶┌──────────────┐      ┌──────────────┐
   (system prompt)      │  session.py  │─────▶│  store.py    │ TaskStore (SQLite)
                        │  Session     │      └──────────────┘
                        └──┬───────┬───┘
       commands.py ───────▶│       │◀───── protocol.py (event vocabulary)
       geometry.py         ▼       ▼
                    ┌──────────┐  ┌──────────────┐
                    │executor.py│ │ platforms/   │ Platform backends
                    │Desktop   │─▶│ base.py      │ (macos, linux, wsl, windows, memory)
                    │Executor  │  └──────────────┘
                    └────┬─────┘
                         ▼
                    drawings.py  (glass nodes, canvases, ink)

   cli.py ─▶ commands / executor / session / server
   server.py ─▶ Session over HTTP (stdlib ThreadingHTTPServer)
   codec.py: standalone media helpers (no internal deps)
```

## Data flow of one turn (`Session.send`)

1. Append the user message to `history`, emit `input.text.append`, record
   `user_text` history in the `TaskStore`.
2. Build messages: `[system prompt] + last history_turns*2 messages`.
   The system prompt includes picture size (when the platform reports one),
   cursor-speed preset, and permanent notes (`task_id=0` note files).
3. Ask the model (`ChatModel.complete`). `ModelError` propagates after
   emitting `model.error`.
4. Parse the reply with `parse_reply(reply, picture, max_bytes=config.max_command_bytes)`:
   - >8192 bytes -> no commands, error `input exceeds 8192-byte limit`
     (`command.error` event).
   - Stops at the first unparseable/invalid line; valid prefix is executed.
5. Execute `commands` via `DesktopExecutor.execute_reply`; emit
   `computer.commands` and `computer.command.results`.
   - On the first executor error: release all holds, mark remaining commands
     skipped with the "rest of the affected reply was skipped" message.
6. Record feedback (`command_result` history). Stop on `hangup`/`stop`.
7. If `max_steps > 1` and commands ran: take a screenshot, append it as a user
   message (`image` = base64 PNG) and ask the model again.

## Command representation

`commands.Command` is a flat dataclass used by every command kind. Fields:
`name, raw, duration_ms, x, y, relative, points, speed, button, modifiers,
key, text, count, scroll_dy, scroll_dx, tint, color, fill, stroke, width,
radius, style, font, emphasized, id, label_text, cx, cy, start_angle,
end_angle, timestamp, cancel, task_id, reason, tool, action, ink_color,
ink_size, ink_points, ink_text`.

`parse_command(line)` parses one line without a picture;
`validate_command(cmd, picture)` checks coordinate bounds; `parse_commands`
is strict; `parse_reply` is lenient and returns `(commands, error)`.

## Execution state (`DesktopExecutor`)

| Attribute | Meaning |
| --- | --- |
| `held_keys`, `held_modifiers`, `held_buttons` | Live hold state |
| `confirmation` | Pending `confirm` click (`Confirmation` dataclass) |
| `stopped` | Set by `hangup`/`stop` |
| `screenshots`, `screenshot_counter` | Captured `Screenshot`s |
| `symbolic_hotkeys_enabled`, `local_mac`, `cursor_speed` | Capability/preset flags |
| `drawings` | `DrawingStore` shared with `Session` |

`CommandResult(command, ok, error, detail)` converts to the wire shape
`{"commandType", "command", "ok", "error"?, "detail"?}` via `to_wire()`.

### Pointer timing

- Explicit SPEED: `distance / speed * 1000` ms; speed > 3000 pt/s (fast) is
  immediate.
- Preset (`deliberate`=600, `balanced`=1200, `fast`=3000): `fast` is
  immediate; otherwise `base * log1p(distance/600)/log(2)` where
 `base = 600/preset*1000` ms, logarithmic timing calibrated at 600 points.

## Drawings (`DrawingStore`)

- `DrawingNode`: `platter, rect, line, polyline, circle, arc, label`;
  geometry in picture pixels; `bounding_box()`, `contains(x, y)`, `to_dict()`.
- `Canvas`: at most 32 (`Canvas list exceeds 32 entries.`); `canvas_list()`
  returns `{id, window, isOpen, owner, drawing}`.
- Node ids are unique across desktop + canvases; updating an existing id on a
  different canvas raises the "exists on both the desktop and a canvas" error.
- A plain left click (single, no modifiers) calls `dismiss_at(x, y)` and
  removes nodes under the pointer on the desktop canvas.
- `InkState` per canvas: active tool, drag state, strokes, selection,
  clipboard, background marker, color/size. Tools: `pen2..pen7`, `text1`,
  `eraser`, `selection`, `bg`. `selection up` promotes the current stroke to
  the selection; paste appends offset copies to strokes.

## Platforms (`scubadive/platforms`)

`Platform` protocol: `displays, picture, screenshot, pointer, move_to, click,
mouse_down, mouse_up, scroll, key_down, key_up, type_text, symbolic_hotkey,
set_clipboard, sleep_ms`. `PlatformCapabilities` flags: `name,
symbolic_hotkeys, confirm, local_mac, ink, drawings, screenshots, key_names,
can_key_text`. `detect_platform()` prefers `SCUBADIVE_PLATFORM`, then
`sys.platform` and WSL detection. `get_platform(name, dry_run=True)` returns a
backend that records actions instead of touching the OS.

## Protocol, codec, store

- `protocol.py`: `WireEvent` encode/decode with a 65,536-byte limit;
  `CLIENT_EVENTS` / `SERVER_EVENTS`; constructors; `EventDecoder`.
- `codec.py`: PCM duration/48 kHz stereo check; Opus encode/decode via
  ffmpeg (Ogg); Annex B splitting/NAL parsing for AVC/HEVC; start-code lengths;
  keyframe detection; `frame_tokens(width, height)` (14-px patch grid).
- `store.py`: `TaskStore` wraps SQLite with the v2 schema; every public
  method is guarded by a re-entrant lock (`_locked`). Task lifecycle:
  `create_task -> activate_task (queues others) -> finish_task/dismiss_task`;
  notes, history, and `snapshot()`.

## Interfaces

- **CLI** (`cli.py`): `platforms, models, parse, exec, run, prompt, serve`.
  `parse`/`exec` accept text from argv or stdin and expand literal `\n` into
  line breaks when the argument contains no real newline.
- **HTTP** (`server.py`): `GET /health`, `GET /v1/models`, `POST /v1/session`,
  `POST /v1/session/<id>/input`, `GET /v1/session/<id>/events` (drains),
  `DELETE /v1/session/<id>`. Sessions are stored in memory per server.
