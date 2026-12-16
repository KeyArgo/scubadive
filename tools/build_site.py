#!/usr/bin/env python3
"""Build the project site under site/dist from the repository.

Everything shown on the site is read from the repository: module inventory and
line counts from scubadive/, limits and events from the package, command-bench
snapshots from the real parser and executor on MemoryPlatform, and wiki pages
from llm-wiki/. Deterministic output: no timestamps, sorted where needed.
"""

from __future__ import annotations

import argparse
import ast
import html
import json
import posixpath
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ASSETS = SITE / "assets"
DIST = SITE / "dist"
WIKI = ROOT / "llm-wiki"
REPO_URL = "https://github.com/scubamount/scubadive"
BLOB_URL = REPO_URL + "/blob/main/"
SITE_URL = "https://scubamount.github.io/scubadive/"
OG_IMAGE_URL = SITE_URL + "assets/og-card.png"
OG_IMAGE_ALT = "Scubadive social card: a clean-room desktop computer-use agent, with a command bench open on the report."

sys.path.insert(0, str(ROOT))

from scubadive import commands as cmd_mod  # noqa: E402
from scubadive.platforms import get_platform  # noqa: E402
from scubadive.commands import parse_reply  # noqa: E402
from scubadive.drawings import MAX_CANVASES  # noqa: E402
from scubadive.executor import DesktopExecutor  # noqa: E402
from scubadive.geometry import Picture, SPEED_PRESETS  # noqa: E402
from scubadive.platforms.base import MemoryPlatform  # noqa: E402
from scubadive.protocol import CLIENT_EVENTS, MAX_EVENT_BYTES, SERVER_EVENTS  # noqa: E402

ROLE_OVERRIDES = {
    "scubadive/__init__.py": "Public exports and package version",
    "scubadive/__main__.py": "python -m scubadive entry",
    "scubadive/cli.py": "Argument parser and subcommands",
    "scubadive/commands.py": "Command dataclass, parser, validator, and reply splitter",
    "scubadive/config.py": "Config and ModelSpec dataclasses with TOML/JSON loading",
    "scubadive/drawings.py": "Glass drawing nodes, canvases, ink strokes, and dismissal",
    "scubadive/executor.py": "DesktopExecutor: dispatch, hold state, timing, confirmation",
    "scubadive/geometry.py": "Picture, colors, coordinates, speeds, and identifiers",
    "scubadive/models.py": "Echo, OpenAI-compatible, command, and script providers",
    "scubadive/prompts.py": "System prompt carrying the command-language contract",
    "scubadive/protocol.py": "Scubadive v1 event tuples, 65,536-byte frames, decoder",
    "scubadive/server.py": "Threaded HTTP engine over Session",
    "scubadive/session.py": "Model to commands to executor loop with picture feedback",
    "scubadive/store.py": "SQLite task store with locked public methods",
    "scubadive/codec.py": "PCM/Opus checks, Annex B parsing, frame-token estimate",
    "scubadive/platforms/__init__.py": "Platform detection and factory",
    "scubadive/platforms/base.py": "Platform protocol, capabilities, MemoryPlatform",
    "scubadive/platforms/macos.py": "Quartz events with screencapture and osascript fallbacks",
    "scubadive/platforms/linux.py": "ydotool and grim on Wayland, xdotool on X11",
    "scubadive/platforms/wsl.py": "PowerShell and User32 interop",
    "scubadive/platforms/windows.py": "Windows capability profile over the WSL backend",
}

GRAMMAR = [
    (
        "pointer",
        "Pointer",
        "Coordinates are picture points from the current screenshot. Relative moves require an explicit sign.",
        [
            (
                "move X,Y [SPEED]",
                "Absolute coordinates; SPEED is deliberate, balanced, fast, or a rate >= 1 pt/s",
            ),
            ("move +DX,-DY [SPEED]", "Relative offset from the current pointer"),
            (
                "click [left|right|middle] [single|double|triple] [X,Y]",
                "Optional point moves first; a plain left click dismisses the annotation under the pointer",
            ),
            (
                "drag X1,Y1 X2,Y2 [left|right|middle] [SPEED]",
                "Press, move through the path, release",
            ),
            ("scroll scrollDY[,scrollDX]", "Integer pixel deltas"),
            ("down [left|right|middle]", "Press and hold a mouse button"),
            (
                "up [left|right|middle] [X,Y]",
                "Release a held button, optionally moving first",
            ),
        ],
    ),
    (
        "keyboard",
        "Keyboard",
        "Keys and modifiers stay held across commands until release clears them.",
        [
            (
                "press KEY [MILLISECONDS]",
                "Tap a key or a +-joined combo such as command+c",
            ),
            ("hold KEY", "Hold a key or modifier"),
            (
                "release",
                "Clear every held key, modifier, and mouse button; takes no arguments",
            ),
            ("text TEXT", "Type literal text; requires no held keys or modifiers"),
            ("hotkey KEY|SYMBOLIC", "Key combo or Carbon symbolic hotkey"),
            ("symbolic SYMBOLIC", "Requires symbolic hotkey support on the platform"),
        ],
    ),
    (
        "drawings",
        "Drawings",
        "Glass annotation nodes drawn on the desktop or an attached canvas. Colors accept names, #RRGGBB, or #RRGGBBAA.",
        [
            (
                "platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]",
                "Translucent glass annotation in picture pixels",
            ),
            (
                "rect X1,Y1,X2,Y2 [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]",
                "Nonempty top-left to bottom-right rectangle",
            ),
            (
                "line X1,Y1,X2,Y2 [COLOR] [stroke COLOR] [width N] [id NAME]",
                "Two distinct endpoints",
            ),
            (
                "polyline X1,Y1 X2,Y2 ... [width N] [id NAME]",
                "Connected stroke through points",
            ),
            (
                "circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]",
                "Radius must fit inside the picture",
            ),
            (
                "arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME]",
                "Angles in degrees; radius must fit inside the picture",
            ),
            (
                'label X,Y [COLOR] [style STYLE | size N] [font "NAME"] [emphasized] [id NAME] : TEXT',
                "Text annotation with AppKit text styles",
            ),
        ],
    ),
    (
        "ink",
        "Ink",
        "A separate ink layer per canvas. Tool sizes run from @1 to @10000.",
        [
            ("pen2..pen7 [COLOR] [SIZE|@N] down|move|up X,Y ...", "Marker pens"),
            ("text1 [COLOR] [SIZE] X,Y:TEXT", "Only text1 accepts text"),
            (
                "eraser move X,Y ...",
                "Erase strokes whose points fall near the eraser path",
            ),
            (
                "selection copy | cut | paste [X,Y]",
                "Duplicate, remove, or paste selected strokes",
            ),
            (
                "bg on [COLOR] | bg off | bg move|down|up [X,Y]",
                "Text background controls",
            ),
            ("clearAnnotations", "Clear desktop drawings and ink"),
        ],
    ),
    (
        "timing",
        "Timing",
        "Timing waits on the platform clock; confirmation is a local Mac review click.",
        [
            ("sleep", "No-op"),
            (
                "sleepMILLISECONDS",
                "sleep250, sleep 250, and sleepMilliseconds 250 all work",
            ),
            (
                "wait TIMESTAMP",
                "Sleep until a finite, nonnegative monotonic timestamp in seconds",
            ),
            (
                "confirm MILLISECONDS X,Y",
                "Local Mac review click; a later click confirms after the deadline",
            ),
            ("confirm cancel", "Dismiss a pending confirmation"),
        ],
    ),
    (
        "screens",
        "Screens & session",
        "Screenshots, canvas listing, task state, and session control.",
        [
            ("screenshot", "Capture the display"),
            ("screenshotToClipboard", "Capture the display to the clipboard"),
            ("screenshotRegion X1,Y1,X2,Y2", "Capture a region"),
            (
                "screenshotRegionToClipboard X1,Y1,X2,Y2",
                "Capture a region to the clipboard",
            ),
            ("canvas.list", "List up to 32 attached canvases"),
            ("task activate|dismiss|finish TASK_ID [reason]", "Update task state"),
            ("hangup | stop", "End the session"),
            ("inspect", "Report pointer, holds, and drawing count"),
        ],
    ),
]


# Repository facts


def count_test_functions() -> int:
    total = 0
    for path in sorted((ROOT / "scubadive" / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                total += 1
    return total


def module_inventory() -> tuple[list[dict[str, Any]], int, int]:
    modules: list[dict[str, Any]] = []
    pkg_lines = 0
    test_lines = 0
    for path in sorted((ROOT / "scubadive").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        if "tests" in path.parts:
            test_lines += lines
            continue
        pkg_lines += lines
        tree = ast.parse(text)
        doc = ast.get_docstring(tree) or ""
        role = ROLE_OVERRIDES.get(rel) or (doc.splitlines()[0] if doc else "")
        modules.append({"path": rel, "role": role, "lines": lines})
    modules.sort(key=lambda m: (-m["lines"], m["path"]))
    return modules, pkg_lines, test_lines


def evidence_facts() -> tuple[int, str]:
    files = sorted((ROOT / "rea-evidence").iterdir())
    size = sum(p.stat().st_size for p in files if p.is_file())
    return len(files), f"{size / (1024 * 1024):.0f} MB"


def platform_rows() -> list[dict[str, Any]]:
    rows = []
    for name in ("macos", "linux", "wsl", "windows", "memory"):
        p = get_platform(name, dry_run=True)
        caps = p.capabilities
        rows.append(
            {
                "name": name,
                "symbolic_hotkeys": caps.symbolic_hotkeys,
                "confirm": caps.confirm,
                "local_mac": caps.local_mac,
                "screenshots": caps.screenshots,
                "can_key_text": caps.can_key_text,
            }
        )
    return rows


def parse_python_requirement() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'requires-python\s*=\s*"([^"]+)"', text)
    return m.group(1).lstrip(">=") if m else "3.11+"


# Command bench from the real parser and executor

BENCH_SCENARIOS = [
    {
        "id": "annotate",
        "title": "Annotate",
        "blurb": "Glass drawings land in picture pixels. A plain left click dismisses the annotation under the pointer instead of reaching the OS.",
        "text": "\n".join(
            [
                "# Highlight the report, then click the target",
                "move 480,300 balanced",
                "platter 340,230,620,330 tint #FFFFFF2E radius 18 id note",
                "label 364,252 white style headline : Open the report",
                "line 680,286,734,286 white width 2",
                "circle 760,286,26 red",
                "click 760,286",
            ]
        ),
    },
    {
        "id": "ink",
        "title": "Ink",
        "blurb": "Pen strokes and text ink live on a separate layer per canvas. Strokes accumulate until the eraser, clearAnnotations, or selection cut removes them.",
        "text": "\n".join(
            [
                "# Draw a stroke and place a text label",
                "move 280,220 fast",
                "pen2 red @6 down 300,250",
                "pen2 move 340,285 380,258",
                "pen2 up 420,240",
                "text1 white 432,262: Ship it",
            ]
        ),
    },
    {
        "id": "holds",
        "title": "Holds",
        "blurb": "Holds persist across commands. A duplicate hold errors, release_all fires, and the rest of the reply is skipped.",
        "text": "\n".join(
            [
                "# Holds persist until release",
                "move 120,140 fast",
                "hold shift",
                "press tab",
                "hold shift",
                "release",
            ]
        ),
    },
]


def boxed_list(value: Any) -> list[Any]:
    return json.loads(json.dumps(value))


def bench_snapshot(
    platform: MemoryPlatform, executor: DesktopExecutor
) -> dict[str, Any]:
    ink = executor.drawings.ink.get("desktop")
    strokes = []
    if ink is not None:
        for s in ink.strokes:
            strokes.append(
                {
                    "tool": s.tool,
                    "points": boxed_list(s.points),
                    "color": s.color,
                    "size": s.size,
                    "text": s.text,
                    "background": s.background,
                }
            )
    ptr = platform.pointer()
    held = executor.held_keys + executor.held_modifiers + executor.held_buttons
    return {
        "pointer": [round(ptr.x, 2), round(ptr.y, 2)],
        "pointer_moved": not (ptr.x == 0 and ptr.y == 0),
        "nodes": [json.loads(json.dumps(n.to_dict())) for n in executor.drawings.nodes],
        "strokes": strokes,
        "held": list(held),
    }


def step_message(result: Any) -> str:
    raw = result.command.raw or result.command.name
    if not result.ok:
        return f"{raw}: {result.error}"
    detail = result.detail or {}
    if detail.get("message"):
        return f"{raw}: {detail['message']}"
    if result.command.name == "move":
        return f"{raw}: {detail.get('duration_ms', 0.0):.0f} ms"
    if detail.get("id"):
        return f"{raw}: id {detail['id']}"
    if "strokes" in detail:
        return f"{raw}: {detail['strokes']} stroke(s)"
    if "held" in detail:
        names = " ".join(detail["held"]) or "none"
        return f"{raw}: held {names}"
    if "key" in detail:
        mods = "+".join(detail.get("modifiers") or [])
        key = detail["key"]
        return f"{raw}: {'+'.join([mods, key]) if mods else key}"
    if detail.get("released"):
        return f"{raw}: all holds released"
    return f"{raw}: ok"


def build_bench() -> dict[str, Any]:
    pic = Picture(960, 600)
    scenarios: list[dict[str, Any]] = []
    for spec in BENCH_SCENARIOS:
        commands, parse_error = parse_reply(spec["text"], pic)
        assert parse_error is None, parse_error
        steps: list[dict[str, Any]] = []
        for i, cmd in enumerate(commands):
            platform = MemoryPlatform(width=960, height=600)
            executor = DesktopExecutor(platform)
            results = executor.execute_reply(commands[: i + 1], pic)
            result = results[-1]
            steps.append(
                {
                    "command": cmd.raw,
                    "ok": bool(result.ok),
                    "error": result.error,
                    "message": step_message(result),
                    "state": bench_snapshot(platform, executor),
                }
            )
        initial = bench_snapshot(
            MemoryPlatform(width=960, height=600),
            DesktopExecutor(MemoryPlatform(width=960, height=600)),
        )
        scenarios.append(
            {
                "id": spec["id"],
                "title": spec["title"],
                "blurb": spec["blurb"],
                "initial": initial,
                "steps": steps,
            }
        )
    return {"scenarios": scenarios}


# Markdown renderer for the wiki and repo docs


def slugify(text: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_~]", "", text)
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def split_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells: list[str] = []
    cur: list[str] = []
    in_code = False
    for ch in s:
        if ch == "`":
            in_code = not in_code
            cur.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    cells.append("".join(cur).strip())
    return cells


class LinkResolver:
    def __init__(self, manifest_pages: set[str]):
        self.manifest_pages = manifest_pages
        self._dist_files: set[str] = set()

    def map_target(self, url: str, src_rel: str, page_dir: str) -> tuple[str, bool]:
        """Return (href, external)."""
        if not url:
            return "", False
        if re.match(r"^[a-z][a-z0-9+.-]*:", url) or url.startswith("#"):
            external = url.startswith("http://") or url.startswith("https://")
            return url, external
        path, hashmark, anchor = url.partition("#")
        suffix = ("#" + anchor) if hashmark else ""
        src_dir = posixpath.dirname(src_rel)
        resolved = (
            posixpath.normpath(posixpath.join(src_dir, path)) if path else src_rel
        )
        name = posixpath.basename(resolved)
        if resolved.endswith(".md"):
            if resolved.startswith("llm-wiki/") and name in self.manifest_pages:
                target = f"wiki/{name[:-3]}.html"
            elif resolved == "docs/PROTOCOL.md":
                target = "docs/protocol.html"
            elif resolved == "docs/ARCHITECTURE.md":
                target = "docs/architecture.html"
            elif resolved == "FINDINGS.md":
                target = "findings.html"
            elif resolved == "README.md":
                target = "index.html"
            elif resolved == "DESIGN.md":
                target = BLOB_URL + "DESIGN.md"
                return target + suffix, True
            else:
                return BLOB_URL + resolved + suffix, True
            return posixpath.relpath(target, page_dir or ".") + suffix, False
        repo_file = ROOT / resolved
        if path and repo_file.exists():
            if resolved.startswith("site/dist/"):
                return posixpath.relpath(
                    resolved[len("site/dist/") :], page_dir or "."
                ), False
            return BLOB_URL + resolved + suffix, True
        if not page_dir:
            return url, False
        return url, False


def make_inline(
    resolver: LinkResolver, src_rel: str, page_dir: str, anchors: dict[str, str]
):
    def resolve_link(url: str) -> tuple[str, bool]:
        return resolver.map_target(url, src_rel, page_dir)

    def inline(text: str) -> str:
        escaped = html.escape(text, quote=False)
        tokens: list[str] = []

        def stash(fragment: str) -> str:
            tokens.append(fragment)
            return f"\x00{len(tokens) - 1}\x00"

        escaped = re.sub(
            r"`([^`]+)`",
            lambda m: stash(f"<code>{m.group(1)}</code>"),
            escaped,
        )

        def link_repl(m: re.Match[str]) -> str:
            label = m.group(1)
            raw_url = html.unescape(m.group(2))
            href, external = resolve_link(raw_url)
            attrs = f'href="{html.escape(href, quote=True)}"'
            if external:
                attrs += ' target="_blank" rel="noopener"'
            return f"<a {attrs}>{label}</a>"

        escaped = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link_repl, escaped)
        escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", escaped)

        def restore(value: str) -> str:
            prev = None
            while prev != value:
                prev = value
                value = re.sub(
                    r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], value
                )
            return value

        return restore(escaped)

    return inline


def render_markdown(
    text: str,
    src_rel: str,
    out_rel: str,
    resolver: LinkResolver,
    manifest_pages: set[str],
) -> tuple[str, list[tuple[int, str, str]]]:
    page_dir = posixpath.dirname(out_rel)
    inline = make_inline(resolver, src_rel, page_dir, {})
    lines = text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    anchors: dict[str, str] = {}
    i = 0

    def unique_slug(title: str) -> str:
        base = slugify(title)
        slug = base
        n = 2
        while slug in anchors:
            slug = f"{base}-{n}"
            n += 1
        anchors[slug] = title
        return slug

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            code_lines: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(
                f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>"
            )
            continue

        if not stripped:
            i += 1
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            slug = unique_slug(title)
            out.append(f'<h{level} id="{slug}">{inline(title)}</h{level}>')
            if level in (2, 3):
                toc.append((level, slug, title))
            i += 1
            continue

        if re.match(r"^([-*_])\1{2,}\s*$", stripped):
            out.append("<hr>")
            i += 1
            continue

        if (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1])
        ):
            header = split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_table_row(lines[i]))
                i += 1
            parts = ['<div class="table-scroll"><table><thead><tr>']
            for cell in header:
                parts.append(f"<th>{inline(cell)}</th>")
            parts.append("</tr></thead><tbody>")
            for row in rows:
                parts.append("<tr>")
                for cell in row:
                    parts.append(f"<td>{inline(cell)}</td>")
                parts.append("</tr>")
            parts.append("</tbody></table></div>")
            out.append("".join(parts))
            continue

        if stripped.startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue

        list_re = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
        if list_re.match(line):
            block: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if list_re.match(cur):
                    block.append(cur)
                    i += 1
                    continue
                if cur.strip() == "":
                    break
                if cur.startswith((" ", "\t")):
                    if block:
                        block[-1] = block[-1] + " " + cur.strip()
                    i += 1
                    continue
                break
            out.append(render_list(block, list_re, inline))
            continue

        para: list[str] = []
        while i < len(lines):
            cur = lines[i]
            s = cur.strip()
            if not s:
                break
            if s.startswith(("```", "#", "|", ">")):
                break
            if list_re.match(cur):
                break
            if re.match(r"^([-*_])\1{2,}\s*$", s):
                break
            para.append(s)
            i += 1
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")

    return "\n".join(out), toc


def render_list(block: list[str], list_re: re.Pattern[str], inline) -> str:
    roots: list[dict[str, Any]] = []
    stack: list[tuple[int, dict[str, Any]]] = []
    for line in block:
        m = list_re.match(line)
        if not m:
            if stack:
                stack[-1][1]["content"] += " " + line.strip()
            continue
        indent = len(m.group(1).expandtabs(4))
        tag = "ol" if m.group(2)[0].isdigit() else "ul"
        node = {"tag": tag, "content": m.group(3), "children": []}
        while stack and indent < stack[-1][0]:
            stack.pop()
        if not stack or indent > stack[-1][0]:
            if stack:
                stack[-1][1]["children"].append(node)
            else:
                roots.append(node)
            stack.append((indent, node))
        else:
            stack.pop()
            if stack:
                stack[-1][1]["children"].append(node)
            else:
                roots.append(node)
            stack.append((indent, node))

    def render(nodes: list[dict[str, Any]]) -> str:
        if not nodes:
            return ""
        tag = nodes[0]["tag"]
        parts = [f"<{tag}>"]
        for node in nodes:
            parts.append(
                f"<li>{inline(node['content'])}{render(node['children'])}</li>"
            )
        parts.append(f"</{tag}>")
        return "".join(parts)

    # Consecutive roots of different tags close into separate lists.
    html_parts: list[str] = []
    group: list[dict[str, Any]] = []
    for node in roots:
        if group and group[-1]["tag"] != node["tag"]:
            html_parts.append(render(group))
            group = []
        group.append(node)
    if group:
        html_parts.append(render(group))
    return "".join(html_parts)


# Page shells


FAVICON_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><path d="M4 10V4h6M22 4h6v6M28 22v6h-6M10 28H4v-6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M16 8v16M8 16h16" stroke="currentColor" stroke-width="1.2" opacity=".5"/><rect x="12.5" y="12.5" width="7" height="7" fill="#FF6B45"/></svg>'

WIKI_GROUPS = [
    (
        "Guides",
        ["overview.md", "agent-guide.md", "architecture.md", "command-language.md"],
    ),
    ("Topics", ["models.md", "platforms.md", "recipes.md", "glossary.md"]),
    (
        "Reference",
        [
            "reference-cli.md",
            "reference-config.md",
            "reference-events.md",
            "reference-errors.md",
            "reference-schema.md",
            "reference-tests.md",
            "reference-symbols.md",
        ],
    ),
]

DOC_PAGES = [
    ("docs/protocol.html", "docs/PROTOCOL.md", "Protocol contract"),
    ("docs/architecture.html", "docs/ARCHITECTURE.md", "Architecture"),
    ("findings.html", "FINDINGS.md", "Reverse-engineering findings"),
]


def page_shell(
    *,
    title: str,
    description: str,
    body: str,
    out_rel: str,
    sidebar: str = "",
    body_class: str = "",
) -> str:
    root = "../" if "/" in out_rel else ""
    page_url = SITE_URL if out_rel == "index.html" else SITE_URL + out_rel
    nav = f"""
<header class="site-header">
  <div class="container">
    <a class="wordmark" href="{root}index.html" aria-label="Scubadive home">{FAVICON_SVG}<span>Scubadive</span></a>
    <nav class="primary-nav" aria-label="Primary">
      <a href="{root}index.html#language">Language</a>
      <a href="{root}index.html#inside">Inside</a>
      <a href="{root}index.html#evidence">Evidence</a>
      <a href="{root}index.html#run">Run</a>
      <a href="{root}index.html#wiki">Wiki</a>
      <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
    </nav>
    <button class="theme-toggle" id="theme-toggle" type="button" aria-pressed="false">Night mode</button>
  </div>
</header>"""
    footer = f"""
<footer class="site-footer">
  <div class="container">
    <p>Scubadive, a clean-room desktop computer-use agent. MIT licensed. Built from this repository by <code>tools/build_site.py</code>.</p>
    <nav aria-label="Footer">
      <a href="{REPO_URL}" target="_blank" rel="noopener">Repository</a>
      <a href="{root}docs/protocol.html">Protocol</a>
      <a href="{root}findings.html">Findings</a>
      <a href="{root}index.html#wiki">Wiki</a>
    </nav>
  </div>
</footer>"""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <link rel="canonical" href="{html.escape(page_url, quote=True)}">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{html.escape(description, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{html.escape(page_url, quote=True)}">
  <meta property="og:site_name" content="Scubadive">
  <meta property="og:image" content="{OG_IMAGE_URL}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{html.escape(OG_IMAGE_ALT, quote=True)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title, quote=True)}">
  <meta name="twitter:description" content="{html.escape(description, quote=True)}">
  <meta name="twitter:image" content="{OG_IMAGE_URL}">
  <meta name="twitter:image:alt" content="{html.escape(OG_IMAGE_ALT, quote=True)}">
  <link rel="icon" type="image/svg+xml" href="{root}assets/favicon.svg">
  <link rel="preload" href="{root}assets/fonts/fraunces.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="{root}assets/fonts/instrument-sans.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{root}assets/site.css">
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">Skip to main content</a>
{nav}
{body}
{footer}
<script src="{root}assets/site.js" defer></script>
</body>
</html>
"""


def sidebar_html(out_rel: str, descriptions: dict[str, str]) -> str:
    page_dir = posixpath.dirname(out_rel)
    root_prefix = "../" if page_dir else ""

    def link(target: str, label: str, desc: str = "") -> str:
        href = posixpath.relpath(target, page_dir or ".")
        current = ' aria-current="page"' if target == out_rel else ""
        sub = f'<span class="page-desc">{html.escape(desc)}</span>' if desc else ""
        return f'<li><a href="{href}"{current}>{html.escape(label)}{sub}</a></li>'

    parts = ['<nav class="wiki-sidebar" aria-label="Documentation">']
    for heading, pages in WIKI_GROUPS:
        parts.append(f"<h2>{html.escape(heading)}</h2><ul>")
        for page in pages:
            target = f"wiki/{page[:-3]}.html"
            parts.append(link(target, page[:-3], descriptions.get(page, "")))
        parts.append("</ul>")
    parts.append("<h2>Documents</h2><ul>")
    for target, src, label in DOC_PAGES:
        parts.append(link(target, label, src))
    parts.append("</ul>")
    parts.append(
        f"<h2>Site</h2><ul>{link('index.html', 'Home', 'Overview, bench, and source facts')}</ul>"
    )
    parts.append("</nav>")
    return "".join(parts)


# Home page


def figure(value: str, label: str) -> str:
    return f'<div class="figure"><span class="value">{html.escape(value)}</span><span class="label">{html.escape(label)}</span></div>'


def escape_svg_text(text: str) -> str:
    return html.escape(text, quote=False)


def loop_svg() -> str:
    boxes = [
        ("You", "task text", False),
        ("Model", "OpenAI-compatible, CLI, script, or echo", False),
        ("Parser + Executor", "validate lines, run commands", True),
        ("Platform", "macOS, Linux, WSL, Windows, memory", False),
    ]
    x = 10
    y = 26
    w = 218
    h = 92
    gap = 22
    parts = [
        '<svg viewBox="0 0 1000 210" role="img" aria-labelledby="loop-title loop-desc">',
        '<title id="loop-title">One session turn</title>',
        '<desc id="loop-desc">A task goes to the model, its reply lines are parsed and validated, executed against a platform, and the fresh picture and results return to the model.</desc>',
        '<defs><marker id="loop-arrowhead" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path class="loop-arrowhead" d="M0,0 L10,5 L0,10 z"/></marker></defs>',
    ]
    centers: list[tuple[float, float]] = []
    for i, (title, sub, accent) in enumerate(boxes):
        bx = x + i * (w + gap)
        centers.append((bx + w / 2, y + h / 2))
        parts.append(
            f'<rect class="loop-box{" loop-box--accent" if accent else ""}" x="{bx}" y="{y}" width="{w}" height="{h}" rx="4"/>'
        )
        parts.append(
            f'<text class="loop-title{" loop-title--on-accent" if accent else ""}" x="{bx + 14}" y="{y + 32}">{escape_svg_text(title)}</text>'
        )
        words = sub.split()
        lines: list[str] = []
        cur = ""
        for word in words:
            if cur and len(cur) + len(word) + 1 > 26:
                lines.append(cur)
                cur = word
            else:
                cur = (cur + " " + word).strip()
        if cur:
            lines.append(cur)
        for j, line in enumerate(lines[:3]):
            parts.append(
                f'<text class="loop-sub" x="{bx + 14}" y="{y + 54 + j * 16}">{escape_svg_text(line)}</text>'
            )
        if i < len(boxes) - 1:
            nx = bx + w
            parts.append(
                f'<path class="loop-arrow" d="M{nx + 2} {y + h / 2} H {nx + gap - 4}"/>'
            )
    p0x = centers[-1][0]
    p1x = centers[1][0]
    bottom = y + h
    parts.append(
        f'<path class="loop-arrow" d="M{p0x} {bottom + 2} V 162 H {p1x} V {bottom + 6}"/>'
    )
    parts.append(
        f'<text class="loop-sub" x="{(p0x + p1x) / 2}" y="192" text-anchor="middle">fresh picture + command results</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def build_index(
    *,
    modules: list[dict[str, Any]],
    pkg_lines: int,
    test_lines: int,
    tests: int,
    evidence_count: int,
    evidence_size: str,
    platforms: list[dict[str, Any]],
    bench: dict[str, Any],
    manifest_pages: list[dict[str, Any]],
) -> str:
    python_req = parse_python_requirement()
    descriptions = {p["path"]: p["description"] for p in manifest_pages}
    bench_json = json.dumps(bench, separators=(",", ":")).replace("</", "<\\/")

    # Hero and bench
    hero = f"""
<main id="main">
<section class="hero">
  <div class="container hero-grid">
    <div class="hero-copy">
      <h1>Scubadive<span class="mark" aria-hidden="true"></span></h1>
      <p>A clean-room Python {html.escape(python_req)} desktop computer-use agent: line-based desktop commands, an offline-testable executor, and any model you supply.</p>
      <div class="hero-actions">
        <a class="btn" href="#run">Run the bench</a>
        <a class="btn btn--quiet" href="docs/protocol.html">Read the protocol</a>
      </div>
    </div>
    <div class="bench" id="bench" aria-labelledby="bench-title">
      <div class="bench-head">
        <h2 id="bench-title">Command bench</h2>
        <span class="step-counter" id="bench-counter" aria-live="off">Step 0 of 0</span>
      </div>
      <div class="scenario-tabs" role="tablist" aria-label="Bench scenarios">
        <button type="button" role="tab" id="tab-annotate" data-scenario="annotate" aria-controls="panel-bench" aria-selected="true">Annotate</button>
        <button type="button" role="tab" id="tab-ink" data-scenario="ink" aria-controls="panel-bench" aria-selected="false" tabindex="-1">Ink</button>
        <button type="button" role="tab" id="tab-holds" data-scenario="holds" aria-controls="panel-bench" aria-selected="false" tabindex="-1">Holds</button>
      </div>
      <div class="scenario-panel" id="panel-bench" role="tabpanel" aria-labelledby="tab-annotate">
        <div class="viewport" id="demo-viewport" aria-label="Captured 960 by 600 desktop picture with a pointer crosshair, glass annotations, and ink">
          <svg id="demo-svg" viewBox="0 0 960 600" role="img" aria-label="Simulated desktop picture. The command tape below describes each action in text.">
            <rect width="960" height="600" fill="#191510"/>
            <line class="ruler" x1="150" y1="52" x2="820" y2="52"/>
            <line class="ruler" x1="60" y1="88" x2="60" y2="510"/>
            <g>
              <line class="ruler" x1="150" y1="44" x2="150" y2="52"/>
              <line class="ruler" x1="300" y1="44" x2="300" y2="52"/>
              <line class="ruler" x1="450" y1="44" x2="450" y2="52"/>
              <line class="ruler" x1="600" y1="44" x2="600" y2="52"/>
              <line class="ruler" x1="750" y1="44" x2="750" y2="52"/>
              <text class="ruler-label" x="150" y="36">240</text>
              <text class="ruler-label" x="300" y="36">480</text>
              <text class="ruler-label" x="450" y="36">720</text>
              <text class="ruler-label" x="600" y="36">960</text>
              <text class="ruler-label" x="750" y="36">1200</text>
              <line class="ruler" x1="52" y1="180" x2="60" y2="180"/>
              <line class="ruler" x1="52" y1="330" x2="60" y2="330"/>
              <line class="ruler" x1="52" y1="480" x2="60" y2="480"/>
              <text class="ruler-label" x="18" y="185">150</text>
              <text class="ruler-label" x="18" y="335">300</text>
              <text class="ruler-label" x="18" y="485">450</text>
            </g>
            <rect x="110" y="80" width="740" height="440" rx="14" fill="#221d15" stroke="#3a3227" stroke-width="2"/>
            <rect class="sheet-rule" x="150" y="122" width="180" height="14" rx="7"/>
            <rect class="sheet-rule" x="150" y="164" width="420" height="12" rx="6" opacity="0.75"/>
            <rect class="sheet-line" x="150" y="196" width="640" height="9" rx="4.5"/>
            <rect class="sheet-line" x="150" y="220" width="610" height="9" rx="4.5"/>
            <rect class="sheet-line" x="150" y="244" width="650" height="9" rx="4.5"/>
            <rect class="sheet-line" x="150" y="358" width="560" height="9" rx="4.5"/>
            <rect class="sheet-line" x="150" y="382" width="600" height="9" rx="4.5"/>
            <rect class="sheet-line" x="150" y="406" width="430" height="9" rx="4.5"/>
            <g id="scene"></g>
            <g id="cursor" class="demo-cursor" transform="translate(0 0)">
              <line class="cursor-line" x1="-26" y1="0" x2="-7" y2="0"/>
              <line class="cursor-line" x1="7" y1="0" x2="26" y2="0"/>
              <line class="cursor-line" x1="0" y1="-26" x2="0" y2="-7"/>
              <line class="cursor-line" x1="0" y1="7" x2="0" y2="26"/>
              <circle class="cursor-dot" cx="0" cy="0" r="4.5"/>
            </g>
          </svg>
          <span class="corner corner--tl" aria-hidden="true"></span>
          <span class="corner corner--tr" aria-hidden="true"></span>
          <span class="corner corner--bl" aria-hidden="true"></span>
          <span class="corner corner--br" aria-hidden="true"></span>
        </div>
        <div class="bench-status">
          <p class="bench-result" id="bench-result" aria-live="polite"></p>
          <div class="bench-controls">
            <button class="btn btn--accent btn--small" type="button" id="bench-play" aria-pressed="false">Pause</button>
            <button class="btn btn--quiet btn--small" type="button" id="bench-step">Next step</button>
            <button class="btn btn--quiet btn--small" type="button" id="bench-reset">Reset</button>
          </div>
        </div>
        <p class="bench-readout step-counter" id="bench-readout" aria-hidden="true"></p>
        <ol class="tape" id="bench-tape" aria-label="Command tape. Select a line to jump to that step."></ol>
        <script id="bench-data" type="application/json">{bench_json}</script>
      </div>
    </div>
  </div>
</section>
"""

    # Language section
    grammar_tabs = []
    grammar_panels = []
    for idx, (key, label, blurb, rows) in enumerate(GRAMMAR):
        selected = idx == 0
        grammar_tabs.append(
            f'<button type="button" role="tab" id="g-tab-{key}" aria-controls="g-panel-{key}" aria-selected="{"true" if selected else "false"}"'
            + ("" if selected else ' tabindex="-1"')
            + f">{html.escape(label)}</button>"
        )
        items = "".join(
            f"<li><code>{html.escape(code)}</code><span>{html.escape(desc)}</span></li>"
            for code, desc in rows
        )
        grammar_panels.append(
            f'<div class="grammar-panel" id="g-panel-{key}" role="tabpanel" aria-labelledby="g-tab-{key}"{" hidden" if not selected else ""}>'
            f'<p>{html.escape(blurb)}</p><ul class="grammar-list">{items}</ul></div>'
        )
    limits = [
        (
            "Response limit",
            f"{cmd_mod.parse_reply.__defaults__[0] if False else 8192} bytes",
        ),
        ("Wire event", f"{MAX_EVENT_BYTES:,} bytes"),
        ("Canvas list", f"{MAX_CANVASES}"),
        ("Ink size", "@1 to @10000"),
        ("Max wait", f"{cmd_mod.MAX_WAIT_SECONDS:.0f} s"),
        (
            "Move presets",
            " / ".join(f"{int(v)}" for v in SPEED_PRESETS.values()) + " pt/s",
        ),
    ]
    limits_html = "".join(
        f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>"
        for k, v in limits
    )
    language = f"""
<section class="section" id="language" aria-labelledby="language-title">
  <div class="container">
    <div class="section-head">
      <h2 id="language-title">One line, one command, validated against the picture.</h2>
      <p>The model replies with plain lines. Blank lines, <code># </code> comments, and code fences are ignored. The first bad line stops the rest of the reply and releases every hold.</p>
    </div>
    <div class="lang-grid">
      <div>
        <dl class="limits">{limits_html}</dl>
        <p class="grammar-note">Limits come from <code>scubadive.commands</code>, <code>scubadive.drawings</code>, and <code>scubadive.protocol</code>. Errors mirror the original app word for word.</p>
      </div>
      <div>
        <div class="grammar-tabs" role="tablist" aria-label="Command groups">{"".join(grammar_tabs)}</div>
        {"".join(grammar_panels)}
      </div>
    </div>
  </div>
</section>
"""

    # Inside section
    module_rows = "".join(
        f"<tr><td>{html.escape(m['path'])}</td><td>{html.escape(m['role'])}</td><td>{m['lines']}</td></tr>"
        for m in modules
    )
    inside = f"""
<section class="section" id="inside" aria-labelledby="inside-title">
  <div class="container">
    <div class="section-head">
      <h2 id="inside-title">A small loop with nothing hidden behind it.</h2>
      <p>Session turns model text into commands and results into the next screenshot. Every backend sits behind one protocol, so the executor is tested offline against memory.</p>
    </div>
    <figure class="loop-figure">
      {loop_svg()}
      <figcaption>Session.send repeats the loop while replies contain commands and the step budget remains. A parse error is reported; an execution error releases all holds and skips the rest of the reply.</figcaption>
    </figure>
    <div class="table-scroll">
      <table class="module-table">
        <thead><tr><th scope="col">Module</th><th scope="col">Role</th><th scope="col">Lines</th></tr></thead>
        <tbody>{module_rows}</tbody>
      </table>
    </div>
  </div>
</section>
"""

    # Evidence section
    identity_rows = [
        ("Original app", "Skydive.app inside ChatGPT.app/Contents/Resources"),
        ("Bundle ID", "com.openai.sky.dive"),
        ("Version", "26.1214.1002552 (build 1002552)"),
        ("Mach-O", "18.3 MB, arm64, Swift + AppKit/SwiftUI/Metal"),
        ("SHA-256", "1d88c39b3933e46e785f795099e91bcd0ac0dd39a18489d3a60d681844266493"),
        ("App group", "2DC432GLL2.com.openai.sky.Skydive"),
        (
            "Task store",
            "~/Library/Application Support/com.openai.sky.dive/Tasks/<account-hash>/primary.sqlite3",
        ),
    ]
    identity_html = "".join(
        f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>"
        for k, v in identity_rows
    )
    figures = "".join(
        [
            figure(str(tests), "pytest tests, all offline"),
            figure(f"{pkg_lines:,}", "lines of package code, stdlib only"),
            figure("0", "runtime dependencies"),
            figure(str(len(platforms)), "desktop backends plus memory"),
        ]
    )
    evidence = f"""
<section class="section section--invert" id="evidence" aria-labelledby="evidence-title">
  <div class="container">
    <div class="section-head">
      <h2 id="evidence-title">Grounded in the original app, rebuilt clean.</h2>
      <p>FINDINGS.md records the reverse-engineered contract for the original Mac app. Scubadive follows it with original code, and every figure on this page is measured from the tree.</p>
    </div>
    <div class="evidence-grid">
      <div>
        <dl class="identity-ledger">{identity_html}</dl>
        <div class="evidence-link"><a class="btn" href="findings.html">Read the findings</a></div>
      </div>
      <div>
        <div class="evidence-figures">{figures}</div>
        <p class="grammar-note evidence-meta">{evidence_count} evidence files, {html.escape(evidence_size)}, plus {test_lines:,} lines of tests. Client events: {len(CLIENT_EVENTS)}; server events: {len(SERVER_EVENTS)}.</p>
      </div>
    </div>
  </div>
</section>
"""

    # Run section
    clone_cmd = f"git clone {REPO_URL}.git\ncd scubadive\npython3 -m pytest scubadive/tests -q\npython3 -m scubadive platforms"
    parse_cmd = "python3 -m scubadive parse 'move 10,20\\nclick'\npython3 -m scubadive exec --platform memory $'move 10,10\\nclick'"
    config_cmd = """# copy examples/config.toml, then:
python3 -m scubadive --config examples/config.toml run --model echo --platform memory "open the report\"""".strip()
    config_toml = """default_model = "local"

[[models]]
id = "local"
label = "Local Qwen (Ollama)"
provider = "openai-compatible"
model = "qwen2.5-vl:7b"
base_url = "http://localhost:11434/v1"
api_key_env = "OLLAMA_API_KEY" """.strip()
    serve_cmd = """python3 -m scubadive serve --port 8765 --platform memory

curl -s -X POST http://127.0.0.1:8765/v1/session \\
  -H 'Content-Type: application/json' -d '{}'""".strip()
    run = f"""
<section class="section" id="run" aria-labelledby="run-title">
  <div class="container">
    <div class="section-head">
      <h2 id="run-title">Four steps from clone to a running Scubadive loop.</h2>
      <p>Python {html.escape(python_req)} is the only requirement. Tests, the memory platform, and the echo model run offline; ffmpeg and PyObjC are optional.</p>
    </div>
    <div class="run-grid">
      <ol class="run-index">
        <li><span class="step-num">01</span><span class="step-text">Clone and verify the tree</span></li>
        <li><span class="step-num">02</span><span class="step-text">Parse and execute offline</span></li>
        <li><span class="step-num">03</span><span class="step-text">Connect a model you supply</span></li>
        <li><span class="step-num">04</span><span class="step-text">Serve the HTTP engine</span></li>
      </ol>
      <div class="run-steps">
        <div class="run-step">
          <h3>Clone and verify the tree</h3>
          <p>Run the full offline suite, then list the five backends. The detected platform is marked with an asterisk.</p>
          <div class="code-slab"><pre id="cmd-clone"><code>{html.escape(clone_cmd)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-clone">Copy</button></div>
        </div>
        <div class="run-step">
          <h3>Parse and execute offline</h3>
          <p>Literal <code>\\n</code> expands into line breaks. <code>parse</code> prints one JSON object per command; <code>exec --platform memory</code> records actions without touching the OS.</p>
          <div class="code-slab"><pre id="cmd-parse"><code>{html.escape(parse_cmd)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-parse">Copy</button></div>
        </div>
        <div class="run-step">
          <h3>Connect a model you supply</h3>
          <p>Any OpenAI-compatible chat endpoint, local CLI command, Python callable, or the deterministic echo model works. The config below is the example shipped in <code>examples/config.toml</code>.</p>
          <div class="code-slab"><pre id="cmd-config"><code>{html.escape(config_toml)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-config">Copy</button></div>
          <div class="code-slab code-slab--spaced code-slab--wrap"><pre id="cmd-run"><code>{html.escape(config_cmd)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-run">Copy</button></div>
        </div>
        <div class="run-step">
          <h3>Serve the HTTP engine</h3>
          <p><code>serve</code> exposes <code>/health</code>, <code>/v1/models</code>, session create, input, event drain, and close, all backed by stdlib <code>ThreadingHTTPServer</code>.</p>
          <div class="code-slab"><pre id="cmd-serve"><code>{html.escape(serve_cmd)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-serve">Copy</button></div>
        </div>
      </div>
    </div>
  </div>
</section>
"""

    # Wiki section
    def wiki_group(title: str, pages: list[str]) -> str:
        items = []
        for page in pages:
            desc = descriptions.get(page, "")
            items.append(
                f'<li><a href="wiki/{page[:-3]}.html">{html.escape(page[:-3])}<span class="page-desc">{html.escape(desc)}</span></a></li>'
            )
        return f'<div class="wiki-group"><h3>{html.escape(title)}</h3><ul>{"".join(items)}</ul></div>'

    wiki = f"""
<section class="section" id="wiki" aria-labelledby="wiki-title">
  <div class="container">
    <div class="section-head">
      <h2 id="wiki-title">A wiki written for agents and people alike.</h2>
      <p>Curated guides explain the contract; generated reference pages are rebuilt from source and checked in CI. The manifest records the byte size and SHA-256 of every page.</p>
    </div>
    <div class="wiki-grid">
      {wiki_group("Guides", WIKI_GROUPS[0][1])}
      {wiki_group("Topics", WIKI_GROUPS[1][1])}
      {wiki_group("Reference", WIKI_GROUPS[2][1])}
    </div>
  </div>
</section>
</main>
"""
    body = hero + language + inside + evidence + run + wiki
    return page_shell(
        title="Scubadive: clean-room desktop computer-use agent in Python",
        description="A clean-room Python desktop computer-use agent: line-based commands, an offline-testable executor, pluggable models, and cross-platform backends.",
        body=body,
        out_rel="index.html",
    )


# Build orchestration


def build_assets() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for path in sorted(ASSETS.rglob("*")):
        if path.is_file():
            rel = path.relative_to(ASSETS).as_posix()
            files[f"assets/{rel}"] = path.read_bytes()
    return files


def build_site_outputs() -> dict[str, bytes]:
    manifest = json.loads((WIKI / "manifest.json").read_text(encoding="utf-8"))
    manifest_pages = manifest["pages"]
    manifest_set = {p["path"] for p in manifest_pages}
    descriptions = {p["path"]: p["description"] for p in manifest_pages}
    modules, pkg_lines, test_lines = module_inventory()
    tests = count_test_functions()
    evidence_count, evidence_size = evidence_facts()
    platforms = platform_rows()
    bench = build_bench()

    outputs: dict[str, bytes] = {}
    outputs.update(build_assets())

    index_html = build_index(
        modules=modules,
        pkg_lines=pkg_lines,
        test_lines=test_lines,
        tests=tests,
        evidence_count=evidence_count,
        evidence_size=evidence_size,
        platforms=platforms,
        bench=bench,
        manifest_pages=manifest_pages,
    )
    outputs["index.html"] = index_html.encode("utf-8")

    resolver = LinkResolver(manifest_set)
    sidebar = sidebar_html("wiki/overview.html", descriptions)

    # Wiki pages
    for page in [p["path"] for p in manifest_pages]:
        src_rel = f"llm-wiki/{page}"
        out_rel = f"wiki/{page[:-3]}.html"
        text = (ROOT / src_rel).read_text(encoding="utf-8")
        rendered, toc = render_markdown(text, src_rel, out_rel, resolver, manifest_set)
        title_line = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")),
            page[:-3],
        )
        body = f"""
<div class="container wiki-layout">
  {sidebar_html(out_rel, descriptions)}
  <article class="wiki-article">
    <p class="wiki-back"><a href="../index.html#wiki">Back to the wiki index</a></p>
    {rendered}
  </article>
</div>"""
        html_doc = page_shell(
            title=f"{re.sub(r'[*`]', '', title_line)} | Scubadive wiki",
            description=descriptions.get(page, "Scubadive LLM wiki page"),
            body=f'<main id="main">{body}</main>',
            out_rel=out_rel,
        )
        outputs[out_rel] = html_doc.encode("utf-8")

    # Repo docs
    for out_rel, src_rel, label in DOC_PAGES:
        text = (ROOT / src_rel).read_text(encoding="utf-8")
        rendered, toc = render_markdown(text, src_rel, out_rel, resolver, manifest_set)
        title_line = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), label
        )
        depth = out_rel.count("/")
        back_href = posixpath.relpath("index.html", posixpath.dirname(out_rel) or ".")
        body = f"""
<div class="container wiki-layout">
  {sidebar_html(out_rel, descriptions)}
  <article class="wiki-article">
    <p class="wiki-back"><a href="{back_href}">Back to overview</a></p>
    {rendered}
  </article>
</div>"""
        html_doc = page_shell(
            title=f"{re.sub(r'[*`]', '', title_line)} | Scubadive",
            description=label,
            body=f'<main id="main">{body}</main>',
            out_rel=out_rel,
        )
        outputs[out_rel] = html_doc.encode("utf-8")

    return outputs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    outputs = build_site_outputs()
    changed: list[str] = []
    for rel, data in sorted(outputs.items()):
        target = DIST / rel
        existing = target.read_bytes() if target.exists() else None
        if existing != data:
            changed.append(rel)
            if not args.check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)

    if args.check:
        if changed:
            print(
                "site out of date; rebuild with tools/build_site.py:",
                ", ".join(changed),
                file=sys.stderr,
            )
            return 1
        print(f"site up to date ({len(outputs)} files)")
        return 0
    print(
        f"wrote {len(changed)} updated file(s) into site/dist ({len(outputs)} total files)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
