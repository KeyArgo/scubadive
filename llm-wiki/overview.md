# Overview

**Scubadive** is a clean-room desktop computer-use agent in Python 3.11+ with
**no runtime dependencies** and **user-supplied models**. It rebuilds the
observable behavior of the original macOS desktop agent shown in
`FINDINGS.md`.

It has two halves:

1. `FINDINGS.md` + `rea-evidence/`: the reverse-engineering record of the
   original macOS app (bundle layout, architecture, wire protocol, command
   language, models/auth/telemetry, local persistence).
2. `scubadive/`: the clean-room implementation that reproduces the documented,
   observable behavior: the line-based desktop command language, the
   desktop-control executor, the glass drawing/ink model, the v1 event
   vocabulary, and the task store. `docs/PROTOCOL.md` is the wire contract.

## What is in the box

| Area | Module(s) | What it does |
| --- | --- | --- |
| Command language | `scubadive/commands.py`, `scubadive/geometry.py` | Parse and validate reply lines into `Command` objects with exact error strings |
| Executor | `scubadive/executor.py` | Runs commands against a platform; tracks held keys/modifiers/buttons, confirmation, screenshots, annotation dismissal |
| Drawings/ink | `scubadive/drawings.py` | Glass annotation nodes, canvases (max 32), ink strokes, selection copy/cut/paste |
| Platforms | `scubadive/platforms/` | `macos`, `linux` (Omarchy/Wayland/X11), `wsl`, `windows`, `memory` |
| Models | `scubadive/models.py`, `scubadive/config.py` | `echo`, `openai-compatible`, `command`, `script` providers and `ModelSpec` config |
| Session loop | `scubadive/session.py`, `scubadive/prompts.py` | model -> parse -> execute -> feedback/picture -> model; system prompt |
| Wire protocol | `scubadive/protocol.py` | Scubadive v1 event vocabulary, 65,536-byte frame limit, decoder |
| Task store | `scubadive/store.py` | SQLite schema modelled on `primary.sqlite3` v2, thread-safe |
| Media helpers | `scubadive/codec.py` | 48 kHz stereo PCM checks, Opus via ffmpeg, Annex B AVC/HEVC parsing, frame-token estimate |
| Interfaces | `scubadive/cli.py`, `scubadive/server.py` | `scubadive` CLI and a stdlib HTTP engine |

## Quick start

```sh
python3 -m pytest scubadive/tests -q         # 91 tests
python3 -m scubadive platforms                # list backends, show detected
python3 -m scubadive prompt --width 1920 --height 1080
python3 -m scubadive run --platform memory "click the button"   # offline echo model
python3 -m scubadive run --config examples/config.toml "open Safari"
python3 -m scubadive serve --port 8765        # HTTP engine
```

There is no build step and no third-party requirement. `pip install -e .`
installs the `scubadive` console script; `python3 -m scubadive` works from the
checkout.

## Repository layout

```
FINDINGS.md            reverse-engineering findings (source of truth)
rea-evidence/          raw analysis artifacts (strings, reflection, Mach-O, xrefs)
docs/PROTOCOL.md       observable wire/command/store contract
docs/ARCHITECTURE.md   implementation walkthrough
scubadive/             clean-room package (stdlib only)
scubadive/platforms/   per-OS backends
scubadive/tests/       pytest suite (91 tests)
tools/build_wiki.py    regenerates the generated pages of this wiki
tools/findrefs.py      ARM64 code-reference scanner used for RE
examples/config.toml   sample user-model configuration
llm-wiki/              this wiki
```

## Design principles

- **Clean-room**: original code and wording; no OpenAI code or assets. Observed
  error strings and limits are reproduced because they are the contract.
- **Stdlib only**: `urllib`, `sqlite3`, `subprocess`, `http.server`, `json`,
  `tomllib`, `dataclasses`. `ffmpeg` is optional (Opus helpers only). PyObjC
  Quartz is optional on macOS (shell fallback otherwise).
- **Pluggable models**: any OpenAI-compatible endpoint, local CLI, Python
  callable, or the offline echo model.
- **Testable offline**: `MemoryPlatform` records every action; the echo model
  makes end-to-end tests deterministic.

## Known omissions (out of clean-room scope)

- WebRTC/LiveKit transport and microphone/system-audio capture (only codec
  helpers exist).
- `files` / `history_blobs` / attachment APIs in `TaskStore` (tables exist,
  no accessors).
- Emitting `session.history` / `memory.history.page` from `Session`.
- A native glass-overlay renderer (drawings are modelled as data; there is no
  on-screen overlay window).
- Sign-in/auth, Statsig analytics, and remote-engine pairing.

Next: [`agent-guide.md`](agent-guide.md) (for LLM agents) or
[`architecture.md`](architecture.md).
