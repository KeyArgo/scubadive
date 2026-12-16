"""Shared geometry: picture size, coordinate parsing, color parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Picture:
    """The current picture (screen frame) in points; a.k.a. picture coordinates."""

    width: float
    height: float

    def contains(self, x: float, y: float) -> bool:
        return 0 <= x <= self.width and 0 <= y <= self.height


COLOR_NAMES = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#FF0000",
    "green": "#00FF00",
    "blue": "#0000FF",
    "yellow": "#FFFF00",
    "orange": "#FFA500",
    "purple": "#800080",
    "pink": "#FFC0CB",
    "gray": "#808080",
    "grey": "#808080",
    "brown": "#A52A2A",
    "cyan": "#00FFFF",
    "magenta": "#FF00FF",
    "clear": "#00000000",
}

_HEX = re.compile(r"^#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?$")


def parse_color(token: str) -> str:
    """Normalize a COLOR token (name, #RRGGBB, #RRGGBBAA) to #RRGGBBAA.

    Raises ValueError for anything else.
    """
    t = token.strip()
    if t.lower() in COLOR_NAMES:
        t = COLOR_NAMES[t.lower()]
    m = _HEX.match(t)
    if not m:
        raise ValueError(f"unknown color {token!r}")
    rgb, alpha = m.group(1), m.group(2)
    return "#" + rgb.upper() + (alpha or "FF").upper()


def parse_identifier(token: str) -> str:
    """Drawing IDs are [A-Za-z0-9][A-Za-z0-9._:-]{0,255}."""
    if not _ID.match(token):
        raise ValueError(f"invalid drawing id {token!r}")
    return token


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,255}$")

SpeedPreset = float


# Preset speeds expressed in desktop points per second. The exact values
# from the original app's prompt are configurable; these defaults follow the
# documented presets: deliberate, balanced, fast.
SPEED_PRESETS = {"deliberate": 600.0, "balanced": 1200.0, "fast": 3000.0}


def parse_speed(token: str) -> float:
    """A speed token is either a preset name or a finite rate >= 1 pt/s."""
    t = token.strip().lower()
    if t in SPEED_PRESETS:
        return SPEED_PRESETS[t]
    v = float(t)
    if not (v >= 1.0) or v != v or v == float("inf"):
        raise ValueError(f"invalid speed {token!r}")
    return v


def parse_number(token: str) -> float:
    v = float(token)
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"invalid number {token!r}")
    return v


def parse_int(token: str, what: str = "integer") -> int:
    if not re.fullmatch(r"[+-]?\d+", token.strip()):
        raise ValueError(f"invalid {what} {token!r}")
    return int(token)


def parse_coord_pair(token: str) -> tuple[str, float, float]:
    """Parse `X,Y` into (mode, x, y) where mode is 'abs' | 'rel'.

    Relative offsets are written with an explicit +/- sign, e.g. `+10,-5` or
    `-10,-5`. Absolute coordinates must lie inside the picture and therefore
    never carry a sign.
    """
    parts = token.split(",")
    if len(parts) != 2:
        raise ValueError(f"expected X,Y, got {token!r}")
    xs, ys = parts[0].strip(), parts[1].strip()
    xs2, ys2 = xs.lstrip("+-"), ys.lstrip("+-")
    if xs.startswith(("+", "-")) or ys.startswith(("+", "-")):
        if not xs2 or not ys2:
            raise ValueError(f"invalid relative coordinates {token!r}")
        return ("rel", parse_number(xs), parse_number(ys))
    return ("abs", parse_number(xs), parse_number(ys))


def clamp_optional(x: Optional[float], lo: float, hi: float) -> Optional[float]:
    if x is None:
        return None
    return max(lo, min(hi, x))
