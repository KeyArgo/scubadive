# Overview

This repository is a **clean-room reimplementation** of the desktop
computer-use agent *Skydive* (`com.openai.sky.dive`, shipped inside ChatGPT on
macOS), rebuilt in Python 3.11+ with **no runtime dependencies** and
**user-supplied models**.

It has two halves:

1. `FINDINGS.md` + `rea-evidence/` — the reverse-engineering record of the
   installed macOS app (bundle layout, architecture, wire protocol, command
   language, models/auth/telemetry, local persistence).
2. `skydive/` — the clean-room implementation that reproduces the documented,
   observable behavior: the line-based desktop command language, the
   desktop-control executor, the glass drawing/ink model, the Skydive v1 event
   vocabulary, and the task store. `docs/PROTOCOL.md` is the wire contract.

## What is in the box

| Area | Module(s) | What it does |
| --- | --- | --- |
| Command language | `skydive/commands.py`, `skydive/geometry.py` | Parse and validate reply lines into `Command` objects with exact error strings |
| Executor | `skydive/executor.py` | Runs commands against a platform; tracks held keys/modifiers/buttons, confirmation, screenshots, annotation dismissal |
| Drawings/ink | `skydive/drawings.py` | Glass annotation nodes, canvases (max 32), ink strokes, selection copy/cut/paste |
| Platforms | `skydive/platforms/` | `macos`, `linux` (Omarchy/Wayland/X11), `wsl`, `windows`, `memory` |
| Models | `skydive/models.py`, `skydive/config.py` | `echo`, `openai-compatible`, `command`, `script` providers and `ModelSpec` config |
| Session loop | `skydive/session.py`, `skydive/prompts.py` | model -> parse -> execute -> feedback/picture -> model; system prompt |
| Wire protocol | `skydive/protocol.py` | Skydive v1 event vocabulary, 65,536-byte frame limit, decoder |
| Task store | `skydive/store.py` | SQLite schema modelled on `primary.sqlite3` v2, thread-safe |
| Media helpers | `skydive/codec.py` | 48 kHz stereo PCM checks, Opus via ffmpeg, Annex B AVC/HEVC parsing, frame-token estimate |
| Interfaces | `skydive/cli.py`, `skydive/server.py` | `skydive` CLI and a stdlib HTTP engine |

## Quick start

```sh
python3 -m pytest skydive/tests -q         # 89 tests
python3 -m skydive platforms                # list backends, show detected
python3 -m skydive prompt --width 1920 --height 1080
python3 -m skydive run --platform memory "click the button"   # offline echo model
python3 -m skydive run --config examples/config.toml "open Safari"
python3 -m skydive serve --port 8765        # HTTP engine
```

There is no build step and no third-party requirement. `pip install -e .`
installs the `skydive` console script; `python3 -m skydive` works from the
checkout.

## Repository layout

```
FINDINGS.md            reverse-engineering findings (source of truth)
rea-evidence/          raw analysis artifacts (strings, reflection, Mach-O, xrefs)
docs/PROTOCOL.md       observable wire/command/store contract
docs/ARCHITECTURE.md   implementation walkthrough
skydive/               clean-room package (stdlib only)
skydive/platforms/     per-OS backends
skydive/tests/         pytest suite (89 tests)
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
