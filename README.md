# Skydive (clean-room)

A clean-room Python reimplementation of the *Skydive* desktop computer-use
agent (`com.openai.sky.dive`, shipped inside ChatGPT on macOS): a
line-based desktop command language executed against a per-OS backend, driven
by **any model you supply** (OpenAI-compatible endpoint, local CLI, Python
callable, or offline echo).

- **No runtime dependencies** — Python 3.11+ standard library only.
- **Pluggable models** — Ollama/vLLM/LM Studio/llama.cpp/OpenAI-compatible,
  command-line models, in-process scripts, deterministic echo.
- **Cross-platform backends** — macOS, Linux/Omarchy (Wayland/Hyprland and
  X11), WSL, native Windows, plus an in-memory platform for tests/demos.
- **Evidence-backed** — behavior and error strings follow `FINDINGS.md` (from
  reverse-engineering the installed app) and `docs/PROTOCOL.md` (the
  observable contract).
- **LLM wiki** — `llm-wiki/` is a self-contained, machine-friendly
  documentation set with generated reference pages and a manifest.

## Quick start

```sh
python3 -m pytest skydive/tests -q                 # 89 tests
python3 -m skydive platforms                       # list backends + detected platform
python3 -m skydive parse 'move 10,20\nclick'       # parse a reply into JSON commands
python3 -m skydive exec --platform memory $'move 10,10\nclick'
python3 -m skydive prompt --width 1920 --height 1080
python3 -m skydive run --config examples/config.toml "open Safari"
python3 -m skydive serve --port 8765 --platform memory
```

Install the console script with `pip install -e .` (or keep using
`python3 -m skydive`).

## CLI

| Command | Purpose |
| --- | --- |
| `skydive platforms` | List platform backends with capabilities and detected platform |
| `skydive models` | List configured models from the config file |
| `skydive parse TEXT` | Parse a reply into commands (`--strict`, `--width/--height`) |
| `skydive exec TEXT` | Execute a reply (`--platform`) |
| `skydive run [PROMPT]` | One-turn or interactive session (`--model`, `--platform`, `--steps`, `--persist`, `--verbose`) |
| `skydive prompt` | Print the system prompt (`--width`, `--height`) |
| `skydive serve` | Run the local HTTP engine (`--host`, `--port`, `--platform`) |

`parse` and `exec` read stdin when no TEXT is given, and expand literal `\n`
into line breaks when the argument contains no real newline.

## Configuration

Config is TOML or JSON (`--config PATH`, or `$SKYDIVE_CONFIG`, or
`~/.config/skydive/config.toml`). See [`examples/config.toml`](examples/config.toml).

```toml
default_model = "local"

[[models]]
id = "local"
provider = "openai-compatible"
model = "qwen2.5-vl:7b"
base_url = "http://localhost:11434/v1"
api_key_env = "OLLAMA_API_KEY"

[[models]]
id = "echo"
provider = "echo"
[models.extra]
reply = "move 10,10\nclick"
```

Providers: `openai-compatible` (POST `<base_url>/chat/completions`, vision
`image_url` data URLs), `command` (argv command; JSON prompt on stdin, reply on
stdout), `script` (in-process callable), `echo` (offline deterministic).

## Library usage

```python
from skydive import Config, Session
from skydive.config import ModelSpec
from skydive.platforms.base import MemoryPlatform

spec = ModelSpec(id="echo", provider="echo", extra={"reply": "move 10,20\nclick"})
platform = MemoryPlatform()
session = Session(spec, platform=platform, config=Config(models=[spec]))
results = session.send("click the thing")
print([(r.command.name, r.ok) for r in results])
print(platform.events)
```

## Repository map

| Path | Contents |
| --- | --- |
| `FINDINGS.md` | Reverse-engineering findings for the shipped macOS app |
| `rea-evidence/` | Raw RE artifacts (strings, reflection, Mach-O summary, xrefs, function index) |
| `docs/PROTOCOL.md` | Wire/command/store contract reproduced by the package |
| `docs/ARCHITECTURE.md` | Implementation walkthrough |
| `skydive/` | Clean-room package (`commands`, `executor`, `drawings`, `platforms/`, `models`, `session`, `store`, `protocol`, `codec`, `cli`, `server`) |
| `skydive/tests/` | pytest suite (89 tests, offline) |
| `llm-wiki/` | LLM-oriented wiki (curated guide + generated references + `manifest.json`) |
| `tools/build_wiki.py` | Regenerates the wiki's generated pages (`--check` for CI) |
| `tools/findrefs.py` | ARM64 code-reference scanner used during RE |
| `examples/config.toml` | Sample user-model configuration |

## Documentation

- [`llm-wiki/index.md`](llm-wiki/index.md) — start here: overview, agent guide,
  architecture, command language, models, platforms, recipes, glossary, and
  auto-generated references (CLI, config, events, errors, symbols, schema, tests).
- [`docs/PROTOCOL.md`](docs/PROTOCOL.md) — the observable contract.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — how the package is put together.
- [`FINDINGS.md`](FINDINGS.md) — what was discovered in the original app.

## Development

```sh
python3 -m pytest skydive/tests -q     # run tests
python3 -m compileall -q skydive       # syntax check
python3 tools/build_wiki.py            # regenerate generated wiki pages
python3 tools/build_wiki.py --check    # fail if the wiki is stale
```

The wiki's generated pages are rebuilt whenever CLI flags, config dataclasses,
event tuples, schema, error strings, or tests change.

## Scope and non-goals

This is a clean-room rebuild of the observable behavior: command language and
semantics, desktop-control executor (holds, confirmation, annotation
dismissal), glass drawing/ink node model, Skydive v1 event vocabulary, task
store snapshots, and the model/platform/session loop. WebRTC/audio transport,
native glass overlays, account auth/telemetry, and remote pairing are out of
scope (see `llm-wiki/overview.md`).

## License

MIT — see [`LICENSE`](LICENSE).
