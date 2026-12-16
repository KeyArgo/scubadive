# Reference: configuration

Dataclass fields and defaults from `scubadive.config`.

## `ModelSpec`

| Field | Type | Default |
| --- | --- | --- |
| `id` | `str` | `(required)` |
| `provider` | `str` | `'openai-compatible'` |
| `model` | `str` | `''` |
| `label` | `str` | `''` |
| `caption` | `str` | `''` |
| `base_url` | `str` | `''` |
| `api_key` | `str` | `''` |
| `api_key_env` | `str` | `''` |
| `command` | `list[str]` | `[]` |
| `reasoning` | `str` | `''` |
| `temperature` | `float | None` | `None` |
| `extra` | `dict[str, Any]` | `{}` |

## `Config`

| Field | Type | Default |
| --- | --- | --- |
| `default_model` | `str` | `'echo'` |
| `models` | `list[ModelSpec]` | `[]` |
| `data_dir` | `Path` | `Path('~/.local/share/scubadive')` |
| `max_command_bytes` | `int` | `8192` |
| `max_reply_bytes` | `int` | `10485760` |
| `max_picture_points` | `float` | `1000000.0` |
| `history_turns` | `int` | `8` |
| `permanent_memory_words` | `int` | `0` |
| `words_per_note` | `int` | `0` |
| `notes_per_task` | `int` | `0` |
| `host` | `str` | `'127.0.0.1'` |
| `port` | `int` | `8765` |
| `platform` | `str` | `''` |
| `extra` | `dict[str, Any]` | `{}` |

## Environment variables

| Variable | Effect |
| --- | --- |
| `SCUBADIVE_CONFIG` | Default config path when `--config` is not passed |
| `SCUBADIVE_DATA_DIR` | Default data directory (contains `scubadive.sqlite3`) |
| `SCUBADIVE_PLATFORM` | Platform override (`macos`, `linux`, `wsl`, `windows`, `memory`) |
| `SCUBADIVE_MODEL_API_KEY` | Set for command models when an API key is configured |
| `OPENAI_BASE_URL` | Fallback base URL for `openai-compatible` models |

Default data dir: `~/.local/share/scubadive` (or `$SCUBADIVE_DATA_DIR` when set)
Store path: `~/.local/share/scubadive/scubadive.sqlite3`

## Loading

- `Config.load(path)` reads `.json` or `.toml` (TOML via `tomllib`).
- If the path does not exist, returns `Config.default()`.
- Default path: `$SCUBADIVE_CONFIG` or `~/.config/scubadive/config.toml`.
- `Config.from_dict(data)` / `Config.to_dict()` round-trip.
- `Config.model(id)` resolves a `ModelSpec`; with no models configured and
  no id requested it returns the built-in `echo` model.
