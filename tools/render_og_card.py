#!/usr/bin/env python3
"""Render the 1200x630 Open Graph card into site/assets/og-card.png.

Requires Playwright with Chromium installed; the generated PNG is committed so
normal site builds and CI stay stdlib-only.
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "tools" / "og_card.html"
OUTPUT = ROOT / "site" / "assets" / "og-card.png"


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.goto(TEMPLATE.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUTPUT), type="png")
        browser.close()
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
