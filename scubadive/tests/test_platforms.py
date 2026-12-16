import os

import pytest

from scubadive.platforms import detect_platform, get_platform
from scubadive.platforms.base import MemoryPlatform


def test_get_platform_memory():
    p = get_platform("memory", width=800, height=600)
    assert isinstance(p, MemoryPlatform)
    assert p.picture().width == 800
    assert p.displays()[0].width == 800


def test_detect_platform_override(monkeypatch):
    monkeypatch.setenv("SCUBADIVE_PLATFORM", "memory")
    assert detect_platform() == "memory"
    monkeypatch.delenv("SCUBADIVE_PLATFORM")
    assert detect_platform() in ("macos", "linux", "windows", "wsl", "memory")


def test_get_platform_unknown():
    with pytest.raises(ValueError):
        get_platform("plan9")


def test_macos_platform_dry_run():
    p = get_platform("macos", dry_run=True)
    assert p.name == "macos"
    assert p.displays()[0].width > 0
    p.move_to(10, 20)
    p.click("left", 2)
    p.key_down("a")
    p.key_up("a")
    p.type_text("hi")
    lk = [e[0] for e in p._events]
    assert "move" in lk and "click" in lk and "type_text" in lk
    assert p.capabilities.local_mac is True


def test_linux_platform_dry_run():
    p = get_platform("linux", dry_run=True)
    assert p.name == "linux"
    p.move_to(10, 20)
    p.click("right", 1)
    p.mouse_down("left")
    p.mouse_up("left")
    p.scroll(10, -10)
    p.key_down("a")
    p.key_up("a")
    p.type_text("hi")
    p.symbolic_hotkey("show_desktop")
    p.set_clipboard("x")
    assert p.pointer().x == 10 and p.pointer().y == 20
    assert p.capabilities.local_mac is False


def test_wsl_platform_dry_run():
    p = get_platform("wsl", dry_run=True)
    assert p.name == "wsl"
    assert p.displays()[0].width > 0
    p.move_to(5, 6)
    p.click("left", 1)
    p.key_down("a")
    p.key_up("a")
    p.type_text("abc")
    p.scroll(120, 0)
    p.set_clipboard("hello")
    assert p.pointer().x == 5 and p.pointer().y == 6


def test_windows_platform_dry_run():
    p = get_platform("windows", dry_run=True)
    assert p.name == "windows"
    assert p.capabilities.name == "windows"
