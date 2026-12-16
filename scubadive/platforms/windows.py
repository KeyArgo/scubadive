"""Windows desktop backend (native PowerShell/User32 interop).

Shares the User32 interop approach with the WSL backend; on native Windows
powershell.exe is always present. Kept as a distinct backend so platform
detection and capability reporting stay explicit.
"""

from __future__ import annotations

from typing import Any

from .wsl import WSLPlatform


class WindowsPlatform(WSLPlatform):
    name = "windows"

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.capabilities.name = "windows"
        self.capabilities.symbolic_hotkeys = False
        self.capabilities.confirm = True
        self.capabilities.local_mac = False
