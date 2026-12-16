# Recipes

All commands assume the repository root as cwd. `python3 -m scubadive` is
equivalent to the installed `scubadive` script.

## Offline: parse and execute a reply

```sh
python3 -m scubadive parse 'move 10,20\nclick'                 # two JSON commands
python3 -m scubadive parse --strict --width 1920 --height 1080 'move 10,20\nclick'
python3 -m scubadive exec --platform memory $'move 10,10\nclick'
printf 'move 5,5\nscroll -10\n' | python3 -m scubadive parse --width 1920 --height 1080
```

`parse`/`exec` expand literal `\n` when the argument has no real newline, and
otherwise treat the argument as real multi-line text. Exit code 1 on parse or
execution errors; commands before the error still print.

## Print the system prompt

```sh
python3 -m scubadive prompt --width 1920 --height 1080
```

## Run with a custom model (TOML config)

`examples/config.toml` contains an Ollama-style local model and an echo model.

```sh
python3 -m scubadive --config examples/config.toml models
python3 -m scubadive --config examples/config.toml run --model echo --platform memory --steps 1 "click"
python3 -m scubadive --config examples/config.toml run --model local --platform memory "open the terminal"
```

`run <prompt>` sends one turn (up to `--steps` model calls); without a prompt
it reads lines from stdin as an interactive loop (`:quit` to exit). `--persist`
writes history/tasks to `Config.store_path()` (`<data_dir>/scubadive.sqlite3`)
instead of `:memory:`. `--verbose` logs emitted events to stderr.

## Run with a command-provider model

`config.toml`:

```toml
default_model = "cli"
[[models]]
id = "cli"
provider = "command"
command = ["python3", "/path/to/my_model.py"]
reasoning = "low"
```

`my_model.py` reads a JSON object on stdin
(`model, messages, prompt, reasoning`) and prints a reply such as `move 10,10\nclick`.

## Python embedding

```python
from scubadive import Config, Session
from scubadive.platforms.base import MemoryPlatform
from scubadive.config import ModelSpec

model_spec = ModelSpec(id="echo", provider="echo", extra={"reply": "move 10,20\nclick"})
platform = MemoryPlatform()
session = Session(model_spec, platform=platform, config=Config(models=[model_spec]))
results = session.send("click the thing", max_steps=1)
for r in results:
    print(r.command.name, r.ok, r.error, r.detail)
print(platform.events)          # recorded actions
```

Access executor internals for assertions: `session.executor.held_keys`,
`session.executor.drawings.nodes`, `session.executor.screenshot_counter`.
Use `on_event=events.append` to collect `SessionEvent`s.

Custom callable model:

```python
from scubadive.config import ModelSpec
from scubadive.models import ScriptModel

spec = ModelSpec(id="scripted", provider="script", reasoning="low")
model = ScriptModel(spec, fn=lambda messages, **kw: "move 5,5\nclick")
```

## HTTP engine

```sh
python3 -m scubadive --config examples/config.toml serve --host 127.0.0.1 --port 8765 --platform memory
```

```sh
curl -s localhost:8765/health
curl -s localhost:8765/v1/models
SID=$(curl -s -X POST localhost:8765/v1/session | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])')
curl -s -X POST localhost:8765/v1/session/$SID/input -H 'Content-Type: application/json' \
  -d '{"text":"click the button","max_steps":1}'
curl -s localhost:8765/v1/session/$SID/events      # drains pending events
curl -s -X DELETE localhost:8765/v1/session/$SID
```

## Glass drawings and ink via Session

```python
from scubadive.commands import parse_commands
from scubadive.drawings import DrawingStore

reply = """\
rect 10,10,110,60 #FF0000 fill #00FF0040 id box
label 20,20 style headline id title : Hello
polyline 0,0 10,10 20,0
pen2 down 5,5
pen2 up 15,15
"""
cmds = parse_commands(reply)
store = DrawingStore()
for c in cmds:
    if c.name == "ink":
        store.apply_ink(c)
    else:
        store.apply_command(c)
print(store.find("box").bounding_box(), store.dismiss_at(50,30))
```

## Working with the task store

```python
from scubadive.store import TaskStore

store = TaskStore(":memory:")
t = store.create_task(title="Demo", request="do something")
store.set_note(0, "preferences.md", "prefer concise answers")
store.set_note(t.id, "notes.md", "task detail")
store.activate_task(t.id)
store.finish_task(t.id, reason="done")
print(store.snapshot()["revision"], store.list_notes())
```

## Protocol helpers

```python
from scubadive.protocol import computer_commands, WireEvent, MAX_EVENT_BYTES

ev = computer_commands([{"type": "move", "x": 1, "y": 2}])
raw = ev.encode()
assert len(raw) <= MAX_EVENT_BYTES
back = WireEvent.decode(raw)
```

## Codec helpers (optional ffmpeg)

```python
from scubadive import codec

assert codec.pcm_bytes_to_monotonic_ms(48000 * 2 * 2) == 1000.0
codec.require_stereo_48k(48000, 2)
units = codec.parse_annex_b(bytes([0, 0, 0, 1, 0x65, 0x88]), codec="avc")
print(codec.frame_tokens(1920, 1080))
```

## Verify changes

```sh
python3 -m pytest scubadive/tests -q
python3 -m compileall -q scubadive
python3 tools/build_wiki.py --check
```
