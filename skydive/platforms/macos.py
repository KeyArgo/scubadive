"""macOS desktop backend.

Uses the native Quartz APIs through PyObjC when installed, otherwise falls
back to shell tools (screencapture, osascript, pbcopy) and records input
actions so the executor still works on a headless/Mac-without-PyObjC box.
"""

from __future__ import annotations

import subprocess
import time
from typing import Any, Optional

from .base import DisplayInfo, PlatformCapabilities, PointerState, Screenshot
from ..geometry import Picture

# macOS ANSI virtual key codes (US layout) for common named keys.
KEY_CODES = {
    "a": 0,
    "s": 1,
    "d": 2,
    "f": 3,
    "h": 4,
    "g": 5,
    "z": 6,
    "x": 7,
    "c": 8,
    "v": 9,
    "b": 11,
    "q": 12,
    "w": 13,
    "e": 14,
    "r": 15,
    "y": 16,
    "t": 17,
    "1": 18,
    "2": 19,
    "3": 20,
    "4": 21,
    "6": 22,
    "5": 23,
    "equal": 24,
    "9": 25,
    "7": 26,
    "minus": 27,
    "8": 28,
    "0": 29,
    "right_bracket": 30,
    "o": 31,
    "u": 32,
    "left_bracket": 33,
    "i": 34,
    "p": 35,
    "return": 36,
    "enter": 36,
    "l": 37,
    "j": 38,
    "apostrophe": 39,
    "k": 40,
    "semicolon": 41,
    "backslash": 42,
    "comma": 43,
    "slash": 44,
    "n": 45,
    "m": 46,
    "period": 47,
    "tab": 48,
    "space": 49,
    "grave": 50,
    "backspace": 51,
    "escape": 53,
    "delete": 117,
    "home": 115,
    "pageup": 116,
    "pagedown": 121,
    "left": 123,
    "right": 124,
    "down": 125,
    "up": 126,
    "command": 55,
    "shift": 56,
    "capslock": 57,
    "option": 58,
    "ctrl": 59,
    "right_shift": 60,
    "right_option": 61,
    "right_ctrl": 62,
    "right_cmd": 54,
    "right_command": 54,
    "control": 59,
    "f1": 122,
    "f2": 120,
    "f3": 99,
    "f4": 118,
    "f5": 96,
    "f6": 97,
    "f7": 98,
    "f8": 100,
    "f9": 101,
    "f10": 109,
    "f11": 103,
    "f12": 111,
}
MODIFIER_FLAGS = {
    "shift": 1 << 17,
    "right_shift": 1 << 17,
    "ctrl": 1 << 18,
    "control": 1 << 18,
    "right_ctrl": 1 << 18,
    "option": 1 << 19,
    "right_option": 1 << 19,
    "command": 1 << 20,
    "right_cmd": 1 << 20,
    "right_command": 1 << 20,
}
SYMBOLIC_HOTKEY_CODES = {
    "spotlight": 65,
    "spotlight_window": 64,
    "mission_control": 32,
    "application_windows": 32,
    "show_desktop": 36,
    "space_left": 123,
    "space_right": 124,
    "next_input_source": 61,
    "previous_input_source": 60,
}


def _have_quartz() -> bool:
    try:
        import Quartz  # noqa: F401

        return True
    except Exception:
        return False


class MacOSPlatform:
    name = "macos"

    def __init__(self, *, dry_run: bool = False, **_: Any):
        self.dry_run = dry_run
        self.capabilities = PlatformCapabilities(
            name="macos",
            symbolic_hotkeys=True,
            confirm=True,
            local_mac=True,
            ink=True,
            drawings=True,
            screenshots=True,
            key_names=tuple(KEY_CODES),
            can_key_text=True,
        )
        self._events: list[tuple] = []

    # Displays and picture
    def displays(self) -> list[DisplayInfo]:
        if _have_quartz():
            import Quartz

            err, display_ids, count = Quartz.CGGetActiveDisplayList(16, None, None)
            out = []
            main = Quartz.CGMainDisplayID()
            for did in display_ids[:count]:
                bounds = Quartz.CGDisplayBounds(did)
                out.append(
                    DisplayInfo(
                        id=str(did),
                        x=float(bounds.origin.x),
                        y=float(bounds.origin.y),
                        width=float(bounds.size.width),
                        height=float(bounds.size.height),
                        primary=did == main,
                    )
                )
            if out:
                return out
        try:
            out = subprocess.run(
                ["system_profiler", "SPDisplaysDataType", "-json"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if out.returncode == 0 and out.stdout:
                import json

                data = json.loads(out.stdout)
                displays = []
                for gpu in data.get("SPDisplaysDataType", []):
                    for i, d in enumerate(gpu.get("spdisplays_ndrvs", [])):
                        res = str(d.get("_spdisplays_resolution", "1920 x 1080"))
                        try:
                            w, h = (
                                float(part.strip().split(" ")[0])
                                for part in res.split("@")[0].split("x")
                            )
                        except Exception:
                            w, h = 1920.0, 1080.0
                        displays.append(
                            DisplayInfo(
                                id=str(i + 1),
                                x=0.0,
                                y=0.0,
                                width=w,
                                height=h,
                                primary=i == 0,
                            )
                        )
                if displays:
                    return displays
        except (OSError, subprocess.SubprocessError):
            pass
        return [DisplayInfo(id="main", x=0, y=0, width=1920, height=1080, primary=True)]

    def picture(self, display_id: str = "") -> Picture:
        d = next((d for d in self.displays() if d.id == display_id), None) or next(
            (d for d in self.displays() if d.primary), self.displays()[0]
        )
        return d.picture()

    def screenshot(self, display_id: str = "") -> Screenshot:
        pic = self.picture(display_id)
        png = b""
        if not self.dry_run:
            args = ["screencapture", "-x", "-t", "png"]
            if display_id and display_id.isdigit():
                args += ["-D", display_id]
            proc = subprocess.run(args, capture_output=True, check=False, timeout=15)
            if proc.returncode == 0:
                png = proc.stdout
        return Screenshot(
            picture=pic,
            png=png,
            display_id=display_id or "main",
            source="screencapture",
        )

    # Pointer
    def pointer(self) -> PointerState:
        if _have_quartz():
            import Quartz

            loc = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
            return PointerState(float(loc.x), float(loc.y), "main")
        return PointerState(0.0, 0.0, "main")

    def move_to(self, x: float, y: float, duration_ms: float = 0.0) -> None:
        self._events.append(("move", x, y, duration_ms))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            event = Quartz.CGEventCreateMouseEvent(
                None, Quartz.kCGEventMouseMoved, (x, y), Quartz.kCGMouseButtonLeft
            )
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
            return
        self._osascript(
            f'tell application "System Events" to set the mouse location to {{{int(x)}, {int(y)}}}'
        )

    def click(self, button: str = "left", count: int = 1) -> None:
        self._events.append(("click", button, count))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            down, up = {
                "left": (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp),
                "right": (Quartz.kCGEventRightMouseDown, Quartz.kCGEventRightMouseUp),
                "middle": (Quartz.kCGEventOtherMouseDown, Quartz.kCGEventOtherMouseUp),
            }[button]
            loc = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
            btn = {
                "left": Quartz.kCGMouseButtonLeft,
                "right": Quartz.kCGMouseButtonRight,
                "middle": Quartz.kCGMouseButtonCenter,
            }[button]
            for _ in range(count):
                for kind in (down, up):
                    ev = Quartz.CGEventCreateMouseEvent(None, kind, loc, btn)
                    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    def mouse_down(self, button: str = "left") -> None:
        self._events.append(("mouse_down", button))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            ev = Quartz.CGEventCreateMouseEvent(
                None,
                Quartz.kCGEventLeftMouseDown,
                Quartz.CGEventGetLocation(Quartz.CGEventCreate(None)),
                Quartz.kCGMouseButtonLeft,
            )
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    def mouse_up(self, button: str = "left") -> None:
        self._events.append(("mouse_up", button))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            ev = Quartz.CGEventCreateMouseEvent(
                None,
                Quartz.kCGEventLeftMouseUp,
                Quartz.CGEventGetLocation(Quartz.CGEventCreate(None)),
                Quartz.kCGMouseButtonLeft,
            )
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    def scroll(self, dy: int, dx: int = 0) -> None:
        self._events.append(("scroll", dy, dx))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            ev = Quartz.CGEventCreateScrollWheelEvent(
                None, Quartz.kCGScrollEventUnitPixel, 2, int(dy), int(dx)
            )
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    # Keyboard
    def _key_code(self, key: str) -> int:
        low = key.lower()
        if low in KEY_CODES:
            return KEY_CODES[low]
        if len(key) == 1:
            # Best-effort: use CGEventCreateKeyboardEvent with 0 and set unicode.
            return 0
        raise ValueError(
            f"key {key!r} is unavailable in the current keyboard layout. Use text for literal text."
        )

    def key_down(self, key: str, modifiers: list[str] | None = None) -> None:
        self._events.append(("key_down", key, tuple(modifiers or [])))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            code = self._key_code(key)
            flags = 0
            for m in modifiers or []:
                flags |= MODIFIER_FLAGS.get(m.lower(), 0)
            ev = Quartz.CGEventCreateKeyboardEvent(None, code, True)
            Quartz.CGEventSetFlags(ev, flags)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    def key_up(self, key: str, modifiers: list[str] | None = None) -> None:
        self._events.append(("key_up", key, tuple(modifiers or [])))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            code = self._key_code(key)
            flags = 0
            for m in modifiers or []:
                flags |= MODIFIER_FLAGS.get(m.lower(), 0)
            ev = Quartz.CGEventCreateKeyboardEvent(None, code, False)
            Quartz.CGEventSetFlags(ev, flags)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    def type_text(self, text: str) -> None:
        self._events.append(("type_text", text))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            for ch in text:
                down = Quartz.CGEventCreateKeyboardEvent(None, 0, True)
                up = Quartz.CGEventCreateKeyboardEvent(None, 0, False)
                Quartz.CGEventKeyboardSetUnicodeString(down, len(ch), ch)
                Quartz.CGEventKeyboardSetUnicodeString(up, len(ch), ch)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
            return
        self._osascript(
            'tell application "System Events" to keystroke ' + _applescript_quote(text)
        )

    def symbolic_hotkey(self, name: str) -> None:
        self._events.append(("symbolic_hotkey", name))
        if self.dry_run:
            return
        if _have_quartz():
            import Quartz

            code = SYMBOLIC_HOTKEY_CODES.get(name)
            if code is not None:
                for is_down in (True, False):
                    ev = Quartz.CGEventCreateKeyboardEvent(None, code, is_down)
                    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)

    # Clipboard and sleep

    def set_clipboard(self, text: str) -> None:
        self._events.append(("clipboard", text))
        if self.dry_run:
            return
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=False, timeout=5)

    def set_clipboard_image(self, shot: Screenshot) -> None:
        if shot.png and not self.dry_run:
            subprocess.run(["pbcopy"], input=shot.png, check=False, timeout=5)

    def sleep_ms(self, ms: float) -> None:
        self._events.append(("sleep", ms))
        if not self.dry_run and ms > 0:
            time.sleep(ms / 1000.0)

    @staticmethod
    def _osascript(script: str) -> None:
        try:
            subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                check=False,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            pass


def _applescript_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
