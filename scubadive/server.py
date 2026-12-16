"""Minimal HTTP engine endpoint for the clean-room Scubadive rebuild.

Endpoints:
  GET  /health                    -> {"ok": true, "platform": ...}
  GET  /v1/models                 -> {"models": [...], "default": ...}
  POST /v1/session                -> create session {"id": ...}
  POST /v1/session/<id>/input     -> submit user text, returns command results
  GET  /v1/session/<id>/events    -> drain events
  DELETE /v1/session/<id>         -> close session

The server is intentionally stdlib-only so it runs anywhere.
"""

from __future__ import annotations

import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import urlparse

from .config import Config, ModelSpec
from .models import ModelRegistry
from .platforms import detect_platform, get_platform
from .session import Session
from .store import TaskStore


class _App:
    def __init__(self, config: Config, platform_name: Optional[str] = None):
        self.config = config
        self.platform_name = platform_name or config.platform or detect_platform()
        self.registry = ModelRegistry(config.models)
        if not any(m.id == "echo" for m in self.registry.specs()):
            self.registry.register(
                ModelSpec(id="echo", provider="echo", extra={"reply": ""})
            )
        self.sessions: dict[str, dict[str, Any]] = {}
        self.lock = threading.Lock()

    def new_session(self) -> str:
        platform = get_platform(self.platform_name)
        store = TaskStore(":memory:")
        events: list[dict[str, Any]] = []
        session = Session(
            self.config.default_model,
            config=self.config,
            platform=platform,
            registry=self.registry,
            store=store,
            on_event=lambda ev: events.append(ev.to_dict()),
        )
        sid = uuid.uuid4().hex
        with self.lock:
            self.sessions[sid] = {"session": session, "events": events}
        return sid


def _make_handler(app: _App):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, obj: Any) -> None:
            data = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self) -> dict[str, Any]:
            n = int(self.headers.get("Content-Length", 0) or 0)
            if n == 0:
                return {}
            try:
                body = json.loads(self.rfile.read(n))
                return body if isinstance(body, dict) else {}
            except json.JSONDecodeError:
                return {}

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/health":
                self._send(200, {"ok": True, "platform": app.platform_name})
                return
            if path == "/v1/models":
                self._send(
                    200,
                    {
                        "default": app.config.default_model,
                        "models": [
                            {
                                "id": m.id,
                                "provider": m.provider,
                                "model": m.model,
                                "label": m.label,
                                "caption": m.caption,
                            }
                            for m in app.registry.specs()
                        ],
                    },
                )
                return
            if path.startswith("/v1/session/") and path.endswith("/events"):
                sid = path[len("/v1/session/") : -len("/events")]
                entry = app.sessions.get(sid)
                if entry is None:
                    self._send(404, {"error": "unknown session"})
                    return
                with app.lock:
                    events, entry["events"] = entry["events"], []
                self._send(200, {"events": events})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            body = self._body()
            if path == "/v1/session":
                sid = app.new_session()
                self._send(200, {"id": sid})
                return
            if path.startswith("/v1/session/") and path.endswith("/input"):
                sid = path[len("/v1/session/") : -len("/input")]
                entry = app.sessions.get(sid)
                if entry is None:
                    self._send(404, {"error": "unknown session"})
                    return
                text = str(body.get("text", ""))
                if not text:
                    self._send(400, {"error": "text is required"})
                    return
                try:
                    results = entry["session"].send(
                        text, max_steps=int(body.get("max_steps", 1))
                    )
                except Exception as exc:  # noqa: BLE001
                    self._send(500, {"error": str(exc)})
                    return
                self._send(200, {"results": [r.to_wire() for r in results]})
                return
            self._send(404, {"error": "not found"})

        def do_DELETE(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path.startswith("/v1/session/"):
                sid = path[len("/v1/session/") :]
                app.sessions.pop(sid, None)
                self._send(200, {"ok": True})
                return
            self._send(404, {"error": "not found"})

        def log_message(self, *args: Any) -> None:
            pass

    return Handler


def make_server(
    config: Config,
    host: str = "127.0.0.1",
    port: int = 8765,
    platform_name: Optional[str] = None,
) -> ThreadingHTTPServer:
    app = _App(config, platform_name)
    httpd = ThreadingHTTPServer((host, port), _make_handler(app))
    httpd.app = app  # type: ignore[attr-defined]
    return httpd


def serve(
    config: Config,
    host: str = "127.0.0.1",
    port: int = 8765,
    platform_name: Optional[str] = None,
) -> int:
    httpd = make_server(config, host, port, platform_name)
    print(
        f"Scubadive engine listening on http://{host}:{port} (platform={httpd.app.platform_name})",
        flush=True,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0
