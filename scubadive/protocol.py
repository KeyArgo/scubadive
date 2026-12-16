"""Scubadive v1 wire protocol event vocabulary.

Events are JSON objects with a `type` field. The vocabulary mirrors the
observed app-server event names; this module provides constructors, validation
(65536-byte frame limit, JSON object shape) and a small buffer/decoder.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

MAX_EVENT_BYTES = 65536

# Client -> engine (model server) events.
CLIENT_EVENTS = (
    "input.text.append",
    "tool.result.submit",
    "computer.label.updated",
    "computer.safety.started",
    "computer.safety.finished",
    "computer.inspect.started",
    "computer.input.nack",
    "telemetry.report",
    "task.activate",
    "task.dismiss",
    "task.finish",
    "memory.attachment.request",
    "memory.attachment.unavailable",
    "memory.attachment.chunk",
    "memory.history.request",
    "canvas.list",
    "annotations.clear",
    "audio_clear",
)

# Engine -> client events.
SERVER_EVENTS = (
    "session.created",
    "session.history",
    "session.state_snapshot",
    "computer.commands",
    "computer.command.results",
    "memory.history.page",
    "session.closed",
)


class ProtocolError(Exception):
    """Raised for an invalid Scubadive v1 event."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class WireEvent:
    type: str
    payload: dict[str, Any] = field(default_factory=dict)
    event_id: str = ""
    observed_at_ntp_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"type": self.type}
        d.update(self.payload)
        if self.event_id:
            d["event_id"] = self.event_id
        if self.observed_at_ntp_ms:
            d["observed_at_ntp_ms"] = self.observed_at_ntp_ms
        return d

    def encode(self) -> bytes:
        return json.dumps(self.to_dict(), separators=(",", ":")).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes | str) -> "WireEvent":
        if isinstance(data, bytes):
            if len(data) > MAX_EVENT_BYTES:
                raise ProtocolError(
                    "oversized", "Scubadive event exceeds 65,536 bytes."
                )
            try:
                data = data.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ProtocolError(
                    "invalid_json", "Scubadive event contains invalid JSON."
                ) from exc
        elif len(data.encode("utf-8")) > MAX_EVENT_BYTES:
            raise ProtocolError("oversized", "Scubadive event exceeds 65,536 bytes.")
        try:
            obj = json.loads(data)
        except json.JSONDecodeError as exc:
            raise ProtocolError(
                "invalid_json", "Scubadive event contains invalid JSON."
            ) from exc
        if not isinstance(obj, dict) or not isinstance(obj.get("type"), str):
            raise ProtocolError(
                "invalid_event", "Scubadive event does not match the v1 protocol."
            )
        payload = {
            k: v
            for k, v in obj.items()
            if k not in ("type", "event_id", "observed_at_ntp_ms")
        }
        return cls(
            type=obj["type"],
            payload=payload,
            event_id=str(obj.get("event_id", "")),
            observed_at_ntp_ms=float(obj.get("observed_at_ntp_ms", 0) or 0),
        )


def event(event_type: str, **fields: Any) -> WireEvent:
    return WireEvent(type=event_type, payload=fields)


def session_created(session_id: str, **fields: Any) -> WireEvent:
    return event("session.created", id=session_id, **fields)


def computer_commands(commands: Iterable[dict[str, Any]], **fields: Any) -> WireEvent:
    return event("computer.commands", commands=list(commands), **fields)


def command_results(results: Iterable[dict[str, Any]], **fields: Any) -> WireEvent:
    return event("computer.command.results", results=list(results), **fields)


def input_text_append(text: str, **fields: Any) -> WireEvent:
    return event("input.text.append", text=text, **fields)


def tool_result_submit(result: Any, **fields: Any) -> WireEvent:
    return event("tool.result.submit", result=result, **fields)


def telemetry_report(**fields: Any) -> WireEvent:
    return event("telemetry.report", **fields)


def task_event(
    action: str, task_id: str = "", reason: str = "", **fields: Any
) -> WireEvent:
    if action not in ("activate", "dismiss", "finish"):
        raise ProtocolError("invalid_event", f"Unsupported task action {action!r}.")
    return event(f"task.{action}", taskID=task_id, reason=reason, **fields)


class EventDecoder:
    """Decodes a stream of length-prefixed or newline-delimited events."""

    def __init__(self, max_bytes: int = MAX_EVENT_BYTES):
        self.max_bytes = max_bytes
        self.unsupported: list[str] = []
        self.errors: list[ProtocolError] = []

    def decode_line(
        self, line: str, known_types: Optional[Iterable[str]] = None
    ) -> Optional[WireEvent]:
        try:
            ev = WireEvent.decode(line)
        except ProtocolError as exc:
            self.errors.append(exc)
            return None
        if known_types is not None and ev.type not in set(known_types):
            self.unsupported.append(ev.type)
            return None
        return ev
