# Reference: symbols

Generated index of every module, class, and function in `skydive/`
(excluding tests). Signatures are shown in Python form. Line numbers
refer to the source file at generation time.

## `skydive.__init__`

Source: `skydive/__init__.py` (module docstring: Clean-room Skydive rebuild: computer-use agent with custom model support.)


## `skydive.__main__`

Source: `skydive/__main__.py` (module docstring: none)


## `skydive.cli`

Source: `skydive/cli.py` (module docstring: Command-line interface for the clean-room Skydive rebuild.)

- `cmd_platforms(args: argparse.Namespace) -> int` (line 26)
- `cmd_models(args: argparse.Namespace) -> int` (line 42)
- `cmd_parse(args: argparse.Namespace) -> int` (line 61)
- `cmd_exec(args: argparse.Namespace) -> int` (line 85)
- `cmd_run(args: argparse.Namespace) -> int` (line 102)
- `cmd_prompt(args: argparse.Namespace) -> int` (line 155)
- `cmd_serve(args: argparse.Namespace) -> int` (line 165)
- `build_parser() -> argparse.ArgumentParser` (line 172)
- `main(argv: Optional[list[str]]=None) -> int` (line 218)

## `skydive.codec`

Source: `skydive/codec.py` (module docstring: Media codec helpers.)

### `class MediaError`(Exception)

- Line 26. 

- `pcm_bytes_to_monotonic_ms(num_bytes: int) -> float` (line 30) — Duration in ms of `num_bytes` of 48 kHz stereo 16-bit PCM.
- `require_stereo_48k(sample_rate: int, channels: int) -> None` (line 35) — Mirror the app's check: 'Skydive audio requires 48 kHz stereo PCM.'
- `opus_available() -> bool` (line 41)
- `encode_opus(pcm: bytes, bitrate: int=64000, frame_ms: int=20) -> bytes` (line 45) — Encode interleaved 16-bit stereo 48 kHz PCM to Opus in an Ogg container.
- `decode_opus(ogg: bytes) -> bytes` (line 65) — Decode an Ogg Opus stream to interleaved 16-bit stereo 48 kHz PCM.
### `class NalUnit`

- Line 91. 
  - `kind(self) -> str` (line 99)

- `split_annex_b(data: bytes) -> list[bytes]` (line 108) — Split an Annex B byte stream into NAL units (without start codes).
- `parse_annex_b(data: bytes, codec: str='avc') -> list[NalUnit]` (line 131) — Parse NAL units with type/keyframe information.
- `annex_b_start_code_lengths(data: bytes) -> list[int]` (line 163) — Return lengths (3 or 4) of the start codes in an Annex B stream.
- `is_keyframe(units: list[NalUnit]) -> bool` (line 184)
- `first_frame_type(data: bytes, codec: str='avc') -> Optional[int]` (line 188)
- `frame_tokens(width: int, height: int) -> int` (line 199) — A rough token cost for one frame (patch-grid estimate).
- `estimate_bits_per_second(points: int, hz: float) -> float` (line 211)

## `skydive.commands`

Source: `skydive/commands.py` (module docstring: The Skydive desktop command language (parser + validator).)

### `class CommandError`(ValueError)

- Line 95. A reply line could not be parsed or failed validation.

### `class Command`

- Line 100. 

- `parse_command(line: str) -> Command` (line 805) — Parse one command line (without validation against a picture).
- `validate_command(cmd: Command, picture: Optional[Picture]) -> None` (line 889) — Validate coordinate ranges and per-command constraints against a picture.
- `parse_commands(text: str, picture: Optional[Picture]=None, max_bytes: Optional[int]=None, stop_on_error: bool=False) -> list[Command]` (line 932) — Parse a model reply into commands.
- `parse_reply(text: str, picture: Optional[Picture]=None, max_bytes: int=8192) -> tuple[list[Command], Optional[str]]` (line 962) — Resilient reply parser.
- `format_command(cmd: Command) -> str` (line 989) — Render a command back to its canonical line form.

## `skydive.config`

Source: `skydive/config.py` (module docstring: Configuration: config file, environment, user model specs.)

### `class ModelSpec`

- Line 15. One user-defined model option.
  - `resolved_api_key(self) -> str` (line 35)

### `class Config`

- Line 44. 
  - `default(cls) -> 'Config'` (line 67)
  - `load(cls, path: 'str | Path | None'=None) -> 'Config'` (line 71) — Load config from JSON or TOML (or the default config directory).
  - `from_dict(cls, data: dict[str, Any]) -> 'Config'` (line 88)
  - `to_dict(self) -> dict[str, Any]` (line 100)
  - `model(self, model_id: str | None=None) -> ModelSpec` (line 105)
  - `store_path(self) -> Path` (line 114)

- `field_names(dc: Any) -> set[str]` (line 118)
- `default_data_dir() -> Path` (line 122)

## `skydive.drawings`

Source: `skydive/drawings.py` (module docstring: Glass drawings and ink layers (annotations).)

### `class DrawingNode`

- Line 22. 
  - `bounding_box(self) -> tuple[float, float, float, float]` (line 44) — (x0, y0, x1, y1) in picture points (approximate for circles/labels).
  - `contains(self, x: float, y: float) -> bool` (line 60)
  - `to_dict(self) -> dict[str, Any]` (line 64)

### `class Canvas`

- Line 95. 

### `class InkStroke`

- Line 103. 

### `class InkState`

- Line 114. Per-canvas ink tool state (mirrors DesktopControl ink overlay).
  - `reset(self) -> None` (line 129)

### `class DrawingError`(ValueError)

- Line 142. Raised when a drawing command cannot be applied.

### `class DrawingStore`

- Line 146. Tracks drawings, canvases and ink for the desktop and attached canvases.
  - `__init__(self, picture: Optional[Picture]=None)` (line 149)
  - `add_canvas(self, canvas_id: str, owner: str='', window: int=0) -> Canvas` (line 158)
  - `close_canvas(self, canvas_id: str) -> None` (line 168)
  - `canvas_list(self) -> list[dict[str, Any]]` (line 174)
  - `apply_command(self, cmd: Command, canvas_id: str='desktop') -> Optional[DrawingNode]` (line 198) — Apply one drawing command and return the created/updated node.
  - `clear(self, canvas_id: Optional[str]=None) -> None` (line 252)
  - `dismiss_at(self, x: float, y: float, canvas_id: str='desktop') -> list[DrawingNode]` (line 262) — A plain left click dismisses the annotation under the point.
  - `find(self, drawing_id: str) -> Optional[DrawingNode]` (line 269)
  - `apply_ink(self, cmd: Command, canvas_id: str='desktop') -> InkState` (line 274)
  - `strokes_append(state: InkState, stroke: InkStroke, offset: list[tuple[float, float]]) -> None` (line 386)
  - `ink_stats(self) -> dict[str, Any]` (line 404)


## `skydive.executor`

Source: `skydive/executor.py` (module docstring: Desktop-control executor.)

### `class ExecutorError`(Exception)

- Line 28. A command could not be executed (holds are released on reply failure).

### `class CommandResult`

- Line 33. 
  - `to_wire(self) -> dict` (line 39)

### `class Confirmation`

- Line 53. 

### `class DesktopExecutor`

- Line 63. Executes commands against a Platform and tracks input state.
  - `__init__(self, platform: Platform, drawings: Optional[DrawingStore]=None, *, clock: Callable[[], float]=time.monotonic, local_mac: Optional[bool]=None, symbolic_hotkeys_enabled: Optional[bool]=None, cursor_speed: str='balanced')` (line 66)
  - `any_held(self) -> bool` (line 99)
  - `release_all(self) -> None` (line 102)
  - `execute(self, cmd: Command, picture: Optional[Picture]=None) -> CommandResult` (line 136) — Execute one command. Raises ExecutorError on failure.
  - `execute_reply(self, commands: list[Command], picture: Optional[Picture]=None) -> list[CommandResult]` (line 155) — Execute a reply's commands in order.

- `platform_picture(platform: Platform) -> Picture` (line 510)

## `skydive.geometry`

Source: `skydive/geometry.py` (module docstring: Shared geometry: picture size, coordinate parsing, color parsing.)

### `class Picture`

- Line 11. The current picture (screen frame) in points; a.k.a. picture coordinates.
  - `contains(self, x: float, y: float) -> bool` (line 17)

- `parse_color(token: str) -> str` (line 42) — Normalize a COLOR token (name, #RRGGBB, #RRGGBBAA) to #RRGGBBAA.
- `parse_identifier(token: str) -> str` (line 57) — Drawing IDs are [A-Za-z0-9][A-Za-z0-9._:-]{0,255}.
- `parse_speed(token: str) -> float` (line 75) — A speed token is either a preset name or a finite rate >= 1 pt/s.
- `parse_number(token: str) -> float` (line 86)
- `parse_int(token: str, what: str='integer') -> int` (line 93)
- `parse_coord_pair(token: str) -> tuple[str, float, float]` (line 99) — Parse `X,Y` into (mode, x, y) where mode is 'abs' | 'rel'.
- `clamp_optional(x: Optional[float], lo: float, hi: float) -> Optional[float]` (line 118)

## `skydive.models`

Source: `skydive/models.py` (module docstring: Chat model providers with pluggable user-supplied models.)

### `class ModelError`(Exception)

- Line 29. Raised when a model provider fails to produce a reply.

### `class ChatMessage`

- Line 34. 
  - `to_dict(self) -> dict[str, Any]` (line 40)

### `class ChatModel`

- Line 48. Base chat model interface.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 53)
  - `__call__(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 56)

### `class ModelResponse`

- Line 61. 

### `class _Provider`(Protocol)

- Line 68. 
  - `__call__(self, spec: ModelSpec, messages: list[ChatMessage], **kwargs: Any) -> ModelResponse` (line 69)

### `class EchoModel`(ChatModel)

- Line 72. Deterministic offline model.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 81)

### `class OpenAICompatibleModel`(ChatModel)

- Line 111. POST /v1/chat/completions to any OpenAI-compatible server.
  - `__init__(self, spec: ModelSpec)` (line 114)
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 123)

### `class CommandModel`(ChatModel)

- Line 161. Run a local command. Prompt is passed as JSON on stdin, reply on stdout.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 164)

### `class ScriptModel`(ChatModel)

- Line 198. In-process Python callable: fn(messages, **kwargs) -> str.
  - `__init__(self, spec: ModelSpec, fn: Callable[..., str] | None=None)` (line 201)
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 205)

### `class ModelRegistry`

- Line 214. Resolves ModelSpec ids to ChatModel instances.
  - `__init__(self, specs: Optional[Iterable[ModelSpec]]=None)` (line 217)
  - `register(self, spec: ModelSpec) -> None` (line 222)
  - `specs(self) -> list[ModelSpec]` (line 225)
  - `spec(self, model_id: str) -> ModelSpec` (line 228)
  - `get(self, model_id: str) -> ChatModel` (line 233)
  - `complete(self, model_id: str, messages: list[ChatMessage], **kwargs: Any) -> str` (line 246)


## `skydive.platforms.__init__`

Source: `skydive/platforms/__init__.py` (module docstring: Platform backends: macOS, Linux/Omarchy, WSL, Windows, and in-memory.)

- `detect_platform() -> str` (line 36)
- `get_platform(name: str | None=None, **kwargs)` (line 51) — Return a Platform implementation for `name` (or the detected one).
- `has_tool(name: str) -> bool` (line 75)

## `skydive.platforms.base`

Source: `skydive/platforms/base.py` (module docstring: Platform abstraction: everything a desktop executor needs from the OS.)

### `class DisplayInfo`

- Line 12. A capturable display in desktop points.
  - `picture(self) -> Picture` (line 23)

### `class Screenshot`

- Line 28. A screen picture: PNG bytes plus its size in points.
  - `as_base64(self) -> str` (line 36)

### `class PointerState`

- Line 43. 

### `class PlatformCapabilities`

- Line 50. What the current platform supports (drives executor validation).

### `class Platform`(Protocol)

- Line 64. Desktop control backend.
  - `displays(self) -> list[DisplayInfo]` (line 70)
  - `picture(self, display_id: str='') -> Picture` (line 72)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 74)
  - `pointer(self) -> PointerState` (line 76)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 78)
  - `click(self, button: str='left', count: int=1) -> None` (line 80)
  - `mouse_down(self, button: str='left') -> None` (line 82)
  - `mouse_up(self, button: str='left') -> None` (line 84)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 86)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 88)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 90)
  - `type_text(self, text: str) -> None` (line 92)
  - `symbolic_hotkey(self, name: str) -> None` (line 94)
  - `set_clipboard(self, text: str) -> None` (line 96)
  - `sleep_ms(self, ms: float) -> None` (line 98)

### `class MemoryPlatform`

- Line 102. In-memory platform used for tests, WSL fallbacks and offline demos.
  - `displays(self) -> list[DisplayInfo]` (line 121)
  - `picture(self, display_id: str='') -> Picture` (line 124)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 127)
  - `pointer(self) -> PointerState` (line 130)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 133)
  - `click(self, button: str='left', count: int=1) -> None` (line 137)
  - `mouse_down(self, button: str='left') -> None` (line 140)
  - `mouse_up(self, button: str='left') -> None` (line 144)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 148)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 151)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 155)
  - `type_text(self, text: str) -> None` (line 159)
  - `symbolic_hotkey(self, name: str) -> None` (line 162)
  - `set_clipboard(self, text: str) -> None` (line 165)
  - `sleep_ms(self, ms: float) -> None` (line 169)


## `skydive.platforms.linux`

Source: `skydive/platforms/linux.py` (module docstring: Linux / Omarchy desktop backend.)

### `class LinuxPlatform`

- Line 41. 
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 44)
  - `displays(self) -> list[DisplayInfo]` (line 117)
  - `picture(self, display_id: str='') -> Picture` (line 125)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 130)
  - `pointer(self) -> PointerState` (line 173)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 186)
  - `click(self, button: str='left', count: int=1) -> None` (line 194)
  - `mouse_down(self, button: str='left') -> None` (line 203)
  - `mouse_up(self, button: str='left') -> None` (line 211)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 219)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 240)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 249)
  - `type_text(self, text: str) -> None` (line 258)
  - `symbolic_hotkey(self, name: str) -> None` (line 265) — Linux has no Carbon symbolic hotkeys; map the common ones.
  - `set_clipboard(self, text: str) -> None` (line 281)
  - `sleep_ms(self, ms: float) -> None` (line 297)


## `skydive.platforms.macos`

Source: `skydive/platforms/macos.py` (module docstring: macOS desktop backend.)

### `class MacOSPlatform`

- Line 61. 
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 64)
  - `displays(self) -> list[DisplayInfo]` (line 81)
  - `picture(self, display_id: str='') -> Picture` (line 126)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 132)
  - `pointer(self) -> PointerState` (line 146)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 154)
  - `click(self, button: str='left', count: int=1) -> None` (line 166)
  - `mouse_down(self, button: str='left') -> None` (line 186)
  - `mouse_up(self, button: str='left') -> None` (line 199)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 212)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 233)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 248)
  - `type_text(self, text: str) -> None` (line 263)
  - `symbolic_hotkey(self, name: str) -> None` (line 282)
  - `set_clipboard(self, text: str) -> None` (line 297)
  - `set_clipboard_image(self, shot: Screenshot) -> None` (line 303)
  - `sleep_ms(self, ms: float) -> None` (line 307)


## `skydive.platforms.windows`

Source: `skydive/platforms/windows.py` (module docstring: Windows desktop backend (native PowerShell/User32 interop).)

### `class WindowsPlatform`(WSLPlatform)

- Line 15. 
  - `__init__(self, **kwargs: Any)` (line 18)


## `skydive.platforms.wsl`

Source: `skydive/platforms/wsl.py` (module docstring: WSL backend: drives Windows through PowerShell / User32 interop.)

### `class WSLPlatform`

- Line 55. 
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 58)
  - `displays(self) -> list[DisplayInfo]` (line 88)
  - `picture(self, display_id: str='') -> Picture` (line 103)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 106)
  - `pointer(self) -> PointerState` (line 129)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 145)
  - `click(self, button: str='left', count: int=1) -> None` (line 162)
  - `mouse_down(self, button: str='left') -> None` (line 168)
  - `mouse_up(self, button: str='left') -> None` (line 176)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 184)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 209)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 215)
  - `type_text(self, text: str) -> None` (line 221)
  - `symbolic_hotkey(self, name: str) -> None` (line 227)
  - `set_clipboard(self, text: str) -> None` (line 230)
  - `sleep_ms(self, ms: float) -> None` (line 235)


## `skydive.prompts`

Source: `skydive/prompts.py` (module docstring: System prompt for the model: the Skydive desktop command language contract.)

- `build_system_prompt(*, picture_width: Optional[float]=None, picture_height: Optional[float]=None, cursor_speed: str='balanced', extra: str='', notes: Optional[dict[str, str]]=None, enabled_tools: Optional[list[str]]=None) -> str` (line 79)

## `skydive.protocol`

Source: `skydive/protocol.py` (module docstring: Skydive v1 wire protocol event vocabulary.)

### `class ProtocolError`(Exception)

- Line 50. Raised for an invalid Skydive v1 event.
  - `__init__(self, code: str, message: str)` (line 53)

### `class WireEvent`

- Line 60. 
  - `to_dict(self) -> dict[str, Any]` (line 66)
  - `encode(self) -> bytes` (line 75)
  - `decode(cls, data: bytes | str) -> 'WireEvent'` (line 79)

- `event(event_type: str, **fields: Any) -> WireEvent` (line 104)
- `session_created(session_id: str, **fields: Any) -> WireEvent` (line 108)
- `computer_commands(commands: Iterable[dict[str, Any]], **fields: Any) -> WireEvent` (line 112)
- `command_results(results: Iterable[dict[str, Any]], **fields: Any) -> WireEvent` (line 116)
- `input_text_append(text: str, **fields: Any) -> WireEvent` (line 120)
- `tool_result_submit(result: Any, **fields: Any) -> WireEvent` (line 124)
- `telemetry_report(**fields: Any) -> WireEvent` (line 128)
- `task_event(action: str, task_id: str='', reason: str='', **fields: Any) -> WireEvent` (line 132)
### `class EventDecoder`

- Line 138. Decodes a stream of length-prefixed or newline-delimited events.
  - `__init__(self, max_bytes: int=MAX_EVENT_BYTES)` (line 141)
  - `decode_line(self, line: str, known_types: Optional[Iterable[str]]=None) -> Optional[WireEvent]` (line 146)


## `skydive.server`

Source: `skydive/server.py` (module docstring: Minimal HTTP engine endpoint for the clean-room Skydive rebuild.)

### `class _App`

- Line 30. 
  - `__init__(self, config: Config, platform_name: Optional[str]=None)` (line 31)
  - `new_session(self) -> str` (line 40)

- `make_server(config: Config, host: str='127.0.0.1', port: int=8765, platform_name: Optional[str]=None) -> ThreadingHTTPServer` (line 145)
- `serve(config: Config, host: str='127.0.0.1', port: int=8765, platform_name: Optional[str]=None) -> int` (line 152)

## `skydive.session`

Source: `skydive/session.py` (module docstring: The Skydive session loop: model -> commands -> executor -> picture -> model.)

### `class SessionEvent`

- Line 29. 
  - `to_dict(self) -> dict[str, Any]` (line 34)

### `class SessionError`(Exception)

- Line 38. 

### `class Session`

- Line 42. One desktop-control conversation.
  - `__init__(self, model: ChatModel | ModelSpec | str | None=None, *, config: Optional[Config]=None, platform: Any=None, executor: Optional[DesktopExecutor]=None, store: Optional[TaskStore]=None, registry: Optional[ModelRegistry]=None, on_event: Optional[Callable[[SessionEvent], None]]=None, platform_name: Optional[str]=None, system_prompt_extra: str='')` (line 45)
  - `picture(self) -> Picture` (line 103)
  - `system_prompt(self) -> str` (line 109)
  - `send(self, text: str, image: Optional[str]=None, *, max_steps: int=1) -> list[CommandResult]` (line 133) — Submit user text, get a model reply, execute it, return results.
  - `list_canvases(self) -> list[dict[str, Any]]` (line 215)


## `skydive.store`

Source: `skydive/store.py` (module docstring: Local task store (SQLite), modelled on Skydive's primary.sqlite3 v2 schema.)

### `class TaskRecord`

- Line 66. 
  - `to_dict(self) -> dict[str, Any]` (line 81)

### `class TaskStoreError`(Exception)

- Line 102. 

### `class TaskStore`

- Line 115. SQLite-backed task store.
  - `__init__(self, path: 'str | Path'=':memory:')` (line 118)
  - `close(self) -> None` (line 129)
  - `revision(self) -> int` (line 135)
  - `next_task_id(self) -> int` (line 149)
  - `create_task(self, title: str='', request: str='', state: str='active', source: str='user', submission_id: str='') -> TaskRecord` (line 155)
  - `get_task(self, task_id: int) -> Optional[TaskRecord]` (line 181)
  - `list_tasks(self, include_hidden: bool=False) -> list[TaskRecord]` (line 202)
  - `save_task(self, rec: TaskRecord) -> TaskRecord` (line 208)
  - `activate_task(self, task_id: int) -> TaskRecord` (line 220)
  - `dismiss_task(self, task_id: int, reason: str='') -> TaskRecord` (line 236)
  - `finish_task(self, task_id: int, reason: str='') -> TaskRecord` (line 247)
  - `delete_task(self, task_id: int) -> None` (line 257)
  - `set_note(self, task_id: int, path: str, contents: str) -> None` (line 271)
  - `get_note(self, task_id: int, path: str) -> Optional[str]` (line 279)
  - `list_notes(self, task_id: Optional[int]=None) -> list[dict[str, Any]]` (line 286)
  - `delete_note(self, task_id: int, path: str) -> None` (line 296)
  - `clear_memory(self) -> None` (line 301) — Clear saved permanent memory (task_id 0 notes).
  - `append_history(self, kind: str, record: dict[str, Any], retention_seconds: float=30 * 86400) -> str` (line 309)
  - `history(self) -> list[dict[str, Any]]` (line 330)
  - `snapshot(self) -> dict[str, Any]` (line 346)
