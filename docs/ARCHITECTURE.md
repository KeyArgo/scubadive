# Architecture

Implementation walkthrough for the clean-room `scubadive/` package. The
user-facing contract lives in [`PROTOCOL.md`](PROTOCOL.md); reverse-engineering
evidence lives in [`../FINDINGS.md`](../FINDINGS.md).

## Package layout

```
scubadive/
  __init__.py          public exports, __version__
  __main__.py          python -m scubadive entry
  config.py            ModelSpec, Config, config file loading (TOML/JSON)
  geometry.py          Picture, color/coord/speed/int parsing
  commands.py          command dataclass, parser, validation, reply parsing
  executor.py          DesktopExecutor, CommandResult, Confirmation, timing
  drawings.py          DrawingNode, Canvas, InkStroke, InkState, DrawingStore
  models.py            ChatMessage, ChatModel providers, ModelRegistry
  prompts.py           system prompt (command language contract)
  session.py           Session loop, SessionEvent, SessionError
  store.py             TaskStore (SQLite v2 schema), TaskRecord, notes, history
  protocol.py          Scubadive v1 events, WireEvent codec, EventDecoder
  codec.py             PCM/Opus, Annex B AVC/HEVC, frame-token estimate
  cli.py               argparse CLI (platforms/models/parse/exec/run/prompt/serve)
  server.py            stdlib HTTP engine (ThreadingHTTPServer)
  platforms/
    __init__.py        detect_platform, get_platform, has_tool
    base.py            Protocol, PlatformCapabilities, DisplayInfo, Screenshot,
                       PointerState, MemoryPlatform
    macos.py           Quartz/PyObjC + screencapture/osascript/pbcopy fallback
    linux.py           ydotool/grim (Wayland/Omarchy) + xdotool/xrandr fallback
    wsl.py             PowerShell/User32 interop, System.Drawing screenshots
    windows.py         WSLPlatform subclass with native Windows profile
  tests/               pytest suite (offline; 91 tests)
```

## Dependency direction

```
geometry -> commands -> executor -> drawings (commands/geometry)
                     -> platforms (geometry)
config -> models -> session -> cli/server
store, protocol, prompts, codec are leaves (no cycles)
```

Dependencies are one-way: `geometry` has no imports from the package;
`commands` imports only `geometry`; `executor` imports `commands`, `drawings`,
`geometry`, `platforms.base`; `session` wires models, executor, prompts,
drawings, store; `cli`/`server` are thin front ends. `codec`, `protocol`, and
`prompts` are standalone.

## One session turn

```
Session.send(text, max_steps=1)
  emit input.text.append; append ChatMessage(user); store.append_history("user_text")
  loop step in range(max_steps):
    messages = [system] + history[-history_turns*2:]
    reply = model.complete(messages)           # ModelError -> emit model.error, raise
    emit model.reply; append assistant message; store assistant_text history
    pic = platform.picture()
    commands, err = parse_reply(reply, pic, max_bytes=config.max_command_bytes)
    emit command.error if err
    if commands:
      emit computer.commands
      results = executor.execute_reply(commands, pic)
      emit computer.command.results per result
      store command_result history
      stop on successful hangup
    else:
      emit reply.no_commands
    if step+1 < max_steps and commands and not stopped:
      append user message with screenshot base64 image, loop again
```

`Session` accepts a `ChatModel`, a model id string, a `ModelSpec`, or any
object with `.complete(messages)`. It defaults to `config.default_model`, a
`ModelRegistry` built from `config.models`, a platform from config/detection,
and an in-memory `TaskStore`.

## Executor semantics

- Dispatch is `_exec_<command.name>`; missing handler raises
  `ExecutorError("Unsupported Scubadive command ...")`.
- `execute_reply` runs commands in order. On the first `ExecutorError`:
  `release_all()`, record the failed command, then append skipped results for
  the remaining commands with `detail={"skipped": True}` and the standard
  "rest of the affected reply was skipped" message.
- Hold state: `held_keys`, `held_modifiers`, `held_buttons` (lists). Mouse
  button holds enforce `Mouse button is already held.` /
  `Mouse button is not held.`; keys/modifiers enforce
  `"<name> is already held. Use release before tapping it."`.
- `hold` on a mouse button executes as `_mouse_down` while keeping command
  name `hold`; `hold <key>` records bare modifiers in `held_modifiers` and
  other keys in `held_keys`.
- `click` with `X,Y` performs a `move` first. A single plain left click checks
  `drawings.dismiss_at(ptr.x, ptr.y)` and, on a hit, returns without clicking
  the platform.
- `confirm` stores a `Confirmation(duration_ms, x, y, started_at, deadline)`
  (local Mac only; holds must be released). A later `click` before the
  deadline returns `{"confirmation": "pending"}`; after it, the executor moves
  to the confirm point and clicks (`"completed"`). `confirm cancel` returns
  `{"cancelled": true}`.
- Pointer timing in `_move_duration_ms`: explicit speed uses
  `distance/speed*1000` (speed > 3000 immediate); preset `fast` is immediate;
  other presets use `base * log1p(distance/600)/ln(2)` where
  `base = 600/preset*1000` ms.
- Screenshots append to `screenshots` and increment `screenshot_counter`;
  region commands keep the region in the detail.
- Drawings/ink require a current display picture (`Skipped command without a
  current display picture.`).
- `task` returns its action/id/reason; `hangup`/`stop` sets `stopped`;
  `inspect` reports pointer, holds, and drawing count.

## Drawings and ink

`DrawingStore(picture)`:
- `nodes: list[DrawingNode]`, each with `kind, id, canvas_id, geometry, style,
  picture_size`, and `bounding_box()`, `contains(x, y)`, `to_dict()`.
- `canvases: list[Canvas]` (max 32); `add_canvas` raises
  `Canvas list exceeds 32 entries.`; `canvas_list()` returns
  `{id, window, isOpen, owner, drawing}` dictionaries.
- `apply_command(cmd, canvas_id="desktop")` handles `clearAnnotations`,
  `canvasList`, and drawing kinds; `_apply_node` generates ids (`kind-N`) when
  omitted, replaces a same-id node on the same canvas, and raises on a
  cross-canvas id conflict.
- `apply_ink(cmd, canvas_id)` maintains per-canvas `InkState` for `pen2..pen7`,
  `text1`, `eraser`, `selection` (copy/cut/paste across strokes with offset),
  and `bg` markers. `dismiss_at(x, y)` returns and removes nodes containing
  the point on a canvas.
- Validation (picture bounds, nonempty platter, circle inside picture, positive
  width/size, color/id formats) happens in `commands.validate_command` and
  parser helpers.

## Models

`ModelRegistry` maps `spec.id -> ChatModel`:
- `EchoModel` reads `spec.extra["replies"]` (popped) or `spec.extra["reply"]`.
- `OpenAICompatibleModel` POSTs JSON to `<base>/chat/completions`
  (`_messages_to_openai` converts `image` messages to `image_url` data URLs),
  applies `temperature`, merges `spec.extra` keys except echo keys, resolves
  the API key (`api_key` then `api_key_env`), and maps errors to `ModelError`.
- `CommandModel` runs `spec.command` with a JSON prompt payload on stdin and
  returns stdout; `ScriptModel` calls a Python callable.
- `ChatModel` is a dataclass with `spec` and `complete`; `ModelResponse` is
  an optional richer return for script models.

## Protocol and codec

- `WireEvent` serializes `{"type", **payload, "event_id"?, "observed_at_ntp_ms"?}`
  compactly; `decode` enforces 65,536 bytes and raises
  `ProtocolError(code, message)` with codes `oversized`, `invalid_json`,
  `invalid_event`. `EventDecoder` collects unknown types in `unsupported` and
  failures in `errors`.
- `CLIENT_EVENTS` and `SERVER_EVENTS` are the Scubadive v1 vocabularies
  (see `llm-wiki/reference-events.md`).
- `codec.py`: `pcm_bytes_to_monotonic_ms`, `require_stereo_48k`, `encode_opus`
  / `decode_opus` (ffmpeg, Ogg), `split_annex_b`, `parse_annex_b` (AVC/HEVC
  NAL types, keyframe flag), `annex_b_start_code_lengths`, `is_keyframe`,
  `first_frame_type`, `frame_tokens` (14-px patch grid),
  `estimate_bits_per_second`.

## Store

`TaskStore(path=":memory:")` executes `SCHEMA_V2` and wraps every public
method with a re-entrant `threading.RLock` (`_locked`). It implements task CRUD
and lifecycle (`create_task`, `get_task`, `list_tasks`, `save_task`,
`activate_task` which queues other active tasks, `dismiss_task` (hidden done),
`finish_task`, `delete_task`), notes (`set_note/get_note/list_notes/
delete_note/clear_memory`), history (`append_history` with
`<session>/window0/itemNNNNNN` ids, `history()`), and `snapshot()`. `state`
revision increments on every mutation via `_bump_state`.

## Interfaces

- **CLI**: argparse with subcommands; `cmd_parse`/`cmd_exec` share
  `_read_reply_text` (stdin or argv; literal `\n` expansion when no real
  newline); `cmd_run` sets up registry/platform/session and either runs one
  prompt or loops on stdin; `cmd_serve` delegates to `server.serve`.
- **HTTP**: `_App` holds config, registry (always includes `echo`), platform
  name, and an in-memory session table. Endpoints are thin wrappers around
  `Session.send`/`events`; `/v1/session/<id>/events` drains the event list
  under the app lock.

## Testing strategy

- Pure parser/validator/drawing/geometry tests (`test_commands.py`).
- Executor tests with `MemoryPlatform` and a fake clock where timing matters
  (`test_executor.py`).
- Model tests against a local `HTTPServer` fixture (`test_models.py`).
- Store/session/protocol/config tests (`test_store_session.py`).
- Codec/drawings/protocol tests (`test_codec_drawings_protocol.py`).
- CLI/HTTP tests (`test_cli_server.py`).
- Dry-run platform tests (`test_platforms.py`).

All 91 tests run offline and finish in a few seconds.
