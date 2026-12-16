"""Platform backends: macOS, Linux/Omarchy, WSL, Windows, and in-memory.

Platform selection:
  * explicit `platform` argument or SCUBADIVE_PLATFORM env override
  * otherwise derived from sys.platform / /proc/version (WSL detection)
"""

from __future__ import annotations

import os
import platform as _platform
import shutil
import sys

from .base import (
    DisplayInfo,
    MemoryPlatform,
    PlatformCapabilities,
    PointerState,
    Screenshot,
)


def _is_wsl() -> bool:
    if not sys.platform.startswith("linux"):
        return False
    if os.environ.get("WSL_DISTRO_NAME"):
        return True
    try:
        with open("/proc/version", "r", encoding="utf-8", errors="replace") as f:
            return "microsoft" in f.read().lower()
    except OSError:
        return False


def detect_platform() -> str:
    override = os.environ.get("SCUBADIVE_PLATFORM", "").strip().lower()
    if override:
        return override
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("win"):
        return "windows"
    if _is_wsl():
        return "wsl"
    if sys.platform.startswith("linux"):
        return "linux"
    return "memory"


def get_platform(name: str | None = None, **kwargs):
    """Return a Platform implementation for `name` (or the detected one)."""
    name = (name or detect_platform()).lower()
    if name in ("memory", "mock", "test"):
        return MemoryPlatform(**kwargs)
    if name == "macos":
        from .macos import MacOSPlatform

        return MacOSPlatform(**kwargs)
    if name == "linux":
        from .linux import LinuxPlatform

        return LinuxPlatform(**kwargs)
    if name == "wsl":
        from .wsl import WSLPlatform

        return WSLPlatform(**kwargs)
    if name in ("windows", "win", "win32"):
        from .windows import WindowsPlatform

        return WindowsPlatform(**kwargs)
    raise ValueError(f"unknown platform {name!r}")


def has_tool(name: str) -> bool:
    return shutil.which(name) is not None


__all__ = [
    "DisplayInfo",
    "MemoryPlatform",
    "PlatformCapabilities",
    "PointerState",
    "Screenshot",
    "detect_platform",
    "get_platform",
    "has_tool",
]
