# Platforms

`scubadive/platforms/` defines one `Platform` protocol (`base.py`) and five
backends. Selection: explicit `--platform` / `Config.platform` /
`SCUBADIVE_PLATFORM`, else `detect_platform()`.

## Detection (`platforms/__init__.py`)

```
SCUBADIVE_PLATFORM env  -> that name
sys.platform darwin   -> macos
sys.platform win*     -> windows
WSL_DISTRO_NAME env or "microsoft" in /proc/version -> wsl
sys.platform linux    -> linux
otherwise             -> memory
```

`get_platform(name, **kwargs)`: aliases `mock`/`test` -> `memory`, `win`/`win32`
-> `windows`; unknown raises `ValueError("unknown platform ...")`.
All backends accept `dry_run=True` (records actions instead of executing OS
calls) and expose `displays()`, `picture()`, `screenshot()`, `pointer()`.

## Capabilities

`PlatformCapabilities(name, symbolic_hotkeys, confirm, local_mac, ink,
drawings, screenshots, key_names, can_key_text)`.

| Backend | symbolic_hotkeys | confirm | local_mac | can_key_text | Notes |
| --- | --- | --- | --- | --- | --- |
| `macos` | yes | yes | yes | yes | Quartz via PyObjC if installed; else screencapture/osascript/pbcopy |
| `linux` | no | yes | no | yes | ydotool/grim (Wayland/Omarchy/Hyprland), xdotool/import/scrot (X11) |
| `wsl` | no | yes | no | yes | PowerShell + User32 interop |
| `windows` | no | yes | no | yes | Same interop as WSL, distinct capability name |
| `memory` | yes | yes | yes | yes | Virtual pointer/keys/clipboard; records `events` |

`local_mac` drives `confirm` (`The confirm command requires the local Mac.`);
`symbolic_hotkeys` drives `hotkey`/`symbolic`; `can_key_text=False` blocks
`text`; `key_names` restricts accepted keys when not `can_key_text`.

## Platform protocol

```python
class Platform(Protocol):
    name: str
    capabilities: PlatformCapabilities
    def displays(self) -> list[DisplayInfo]
    def picture(self, display_id="") -> Picture
    def screenshot(self, display_id="") -> Screenshot
    def pointer(self) -> PointerState
    def move_to(self, x, y, duration_ms=0.0) -> None
    def click(self, button="left", count=1) -> None
    def mouse_down(self, button="left") -> None
    def mouse_up(self, button="left") -> None
    def scroll(self, dy, dx=0) -> None
    def key_down(self, key, modifiers=None) -> None
    def key_up(self, key, modifiers=None) -> None
    def type_text(self, text) -> None
    def symbolic_hotkey(self, name) -> None
    def set_clipboard(self, text) -> None
    def sleep_ms(self, ms) -> None
```

Supporting types: `DisplayInfo(id, x, y, width, height, primary, name)` with
`picture()`; `Screenshot(picture, png, display_id, source)` with
`as_base64()`; `PointerState(x, y, display_id)`.

## Backend notes

### macOS (`platforms/macos.py`)

- Uses `Quartz` when importable; otherwise shell fallbacks.
- `displays()`: `CGGetActiveDisplayList` or `system_profiler -json` fallback
  to 1920x1080.
- Screenshot: `screencapture -x -t png`.
- Input: `CGEvent` move/click/scroll/key, unicode keyboard events or osascript
  for `type_text`, `pbcopy` for clipboard, `set_clipboard_image` available.
- Symbolic hotkeys map to synthetic Carbon key events.
- Key maps: `KEY_CODES` (ANSI virtual keys), `MODIFIER_FLAGS`,
  `SYMBOLIC_HOTKEY_CODES`.

### Linux / Omarchy (`platforms/linux.py`)

- Displays: `hyprctl monitors -j` on Hyprland; `xrandr` on X11; fallback.
- Screenshots: `grim` (Wayland) / `import` / `scrot`.
- Input: `ydotool` (keycodes in `KEY_CODES_YDOTOOL`, modifiers
  `MODIFIER_CODES`) or `xdotool`.
- `symbolic_hotkey` maps a subset (`spotlight`, `show_desktop`, `space_left`,
  `space_right`, ...) to key combos.
- Clipboard: `wl-copy` / `xclip` / `xsel`.
- Headless/CI mode records actions if tools are missing.

### WSL (`platforms/wsl.py`) and Windows (`platforms/windows.py`)

- PowerShell scripts import `user32.dll` and System.Drawing:
  virtual screen metrics, base64 PNG screenshot, `GetCursorPos`/`SetCursorPos`,
  `mouse_event` (wheel flag 0x0800), `keybd_event`, `Set-Clipboard`.
- `VK_CODES` maps key names; `CHAR_VK` handles punctuation for text.
- `WindowsPlatform` subclasses `WSLPlatform` with `name="windows"` and the
  Windows capability profile (same `confirm=True`, no local Mac).
- Dry-run/fallback records actions when `powershell.exe` is absent.

### Memory (`platforms/base.py`)

`MemoryPlatform(width=1920, height=1080, dry_run=False)` keeps a virtual
pointer, held buttons/keys, clipboard, and an `events` list of tuples
(`("move", x, y, duration_ms)`, `("click", button, count, x, y)`,
`("key_down", key, modifiers)`, `("type_text", text)`, ...). Used by tests,
offline demos, and `--platform memory`.

## Testing platforms

`python3 -m scubadive platforms` lists all five backends with display counts
and capability flags and marks the detected one with `*`.
Tests (`scubadive/tests/test_platforms.py`) exercise each backend in dry-run mode.
