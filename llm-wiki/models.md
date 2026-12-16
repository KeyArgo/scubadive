# Models (user supplied)

`scubadive/models.py` + `scubadive/config.py`. The package never talks to an
OpenAI-hosted service unless you configure one. All models implement
`ChatModel.complete(messages: list[ChatMessage], **kwargs) -> str`.

`ChatMessage(role, content="", image=None, name="")` where `image` is base64
PNG/JPEG for vision-capable providers.

## Providers

| `provider` value | Class | Behaviour |
| --- | --- | --- |
| `echo` | `EchoModel` | Pops `spec.extra["replies"]` (list) or returns `spec.extra["reply"]`; otherwise `""`. Offline, deterministic. |
| `openai-compatible` (also `openai`, `openai_compatible`, `http`) | `OpenAICompatibleModel` | POST `<base_url>/chat/completions`, OpenAI chat body, optional `Authorization: Bearer <key>`, returns `choices[0].message.content` |
| `command` (also `cli`, `exec`) | `CommandModel` | Runs `spec.command`; JSON prompt on stdin; stdout is the reply |
| `script` (also `python`) | `ScriptModel` | Calls `spec.extra["fn"]` in-process; returns `str` or `ModelResponse` |

### OpenAI-compatible details

- Endpoint: `base_url` (or `OPENAI_BASE_URL` env, or
  `https://api.openai.com/v1`) + `/chat/completions`; a base already ending in
  `/chat/completions` is used as-is.
- Body: `{"model", "messages", "stream": false}`; `temperature` if set;
  extra `spec.extra` keys other than `replies`/`reply` are merged with
  `setdefault` (so raw provider options pass through).
- Vision: a `ChatMessage` with `image` and role `user` becomes content parts
  `[{"type":"text","text":...},{"type":"image_url","image_url":{"url":
  "data:image/png;base64,<image>"}}]`.
- Errors: HTTP failures raise `ModelError("model HTTP <code>: <body[:500]>")`;
  connection errors `ModelError("model connection failed: ...")`; unexpected
  JSON `ModelError("unexpected model response: ...")`.
- Timeout: `kwargs["timeout"]` or `spec.extra["timeout"]` or 120 s.

### Command model details

- `spec.command` is argv (`["my-cli", "--flag"]`).
- Stdin payload (JSON):
  `{"model", "messages": [{"role","content", optional "name"}], "prompt": "role: content\n\n...", "reasoning": spec.reasoning}`.
- Env: `SCUBADIVE_MODEL_API_KEY` is set from the resolved API key if present.
- Non-zero exit raises `ModelError("command model exited <code>: <stderr[:500]>")`;
  empty command `ModelError("command model has no command")`.

## Configuration (`ModelSpec`)

Fields: `id, provider, model, label, caption, base_url, api_key, api_key_env,
command, reasoning, temperature, extra`.

- `id` is the option name used in `--model`, `default_model`, and the HTTP
  `/v1/models` response.
- `api_key` wins; otherwise `os.environ[api_key_env]`.
- `Config.default_model` defaults to `"echo"`. With no models configured,
  `Config.model()` returns the built-in echo spec.
- `ModelRegistry(specs)` provides `register, specs, spec(id), get(id),
  complete(id, messages)`; unknown provider -> `ModelError("unknown model provider ...")`.

Example TOML (also in `examples/config.toml`):

```toml
default_model = "local"

[[models]]
id = "local"
provider = "openai-compatible"
model = "qwen2.5-vl:7b"
base_url = "http://localhost:11434/v1"
api_key_env = "OLLAMA_API_KEY"
temperature = 0.2

[[models]]
id = "echo"
provider = "echo"
[models.extra]
reply = "move 10,10\nclick"
```

## Adding a provider

1. Subclass `ChatModel` and implement `complete(messages, **kwargs) -> str`.
2. Register its name in `ModelRegistry.get` (map to your class).
3. Add a test in `scubadive/tests/test_models.py` (local `HTTPServer` fixture
   pattern avoids network).
4. Re-run `python3 tools/build_wiki.py` if you changed `ModelSpec`/`Config`.
