"""Local task store (SQLite), modelled on the original primary.sqlite3 v2 schema.

Tables: state, pending, tasks, files, file_task_refs, history_items,
history_blobs, history_session, file_item_refs. Also a separate simple notes
table for memory notes (memory.md, preferences.md, task notes).

Task records are JSON blobs:
    id, changed, title, state, request, created, activated, deactivated,
    last_accessed, hidden, source, submission_id
"""

from __future__ import annotations

import functools
import json
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS state (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1), revision INTEGER NOT NULL,
  last_update_id TEXT, last_digest BLOB, writer_epoch TEXT, next_task_id INTEGER NOT NULL,
  import_id TEXT, import_started REAL, last_receipt_id TEXT, last_receipt_revision INTEGER);
INSERT OR IGNORE INTO state(singleton,revision,next_task_id) VALUES(1,0,1);
CREATE TABLE IF NOT EXISTS pending (
  sequence INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, payload BLOB NOT NULL,
  accepted INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY CHECK(id>0), record BLOB NOT NULL, wire_bytes INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY NOT NULL CHECK(length(id)>0), owner_task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
  revision INTEGER NOT NULL CHECK(revision>=1), ciphertext TEXT NOT NULL CHECK(length(ciphertext)>0),
  wire_bytes INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS file_task_refs (
  file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,
  task_id INTEGER NOT NULL REFERENCES tasks(id) DEFERRABLE INITIALLY DEFERRED,
  PRIMARY KEY(file_id,task_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS history_items (
  id TEXT PRIMARY KEY NOT NULL, kind TEXT NOT NULL, created REAL NOT NULL, expires_at REAL NOT NULL,
  revision INTEGER NOT NULL, record BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS file_item_refs (
  file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,
  item_id TEXT NOT NULL REFERENCES history_items(id) DEFERRABLE INITIALLY DEFERRED,
  PRIMARY KEY(file_id,item_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS history_blobs (
  id TEXT PRIMARY KEY NOT NULL, item_id TEXT NOT NULL REFERENCES history_items(id) ON DELETE CASCADE,
  media_type TEXT NOT NULL, byte_count INTEGER NOT NULL CHECK(byte_count BETWEEN 1 AND 8388608),
  sealed BLOB NOT NULL CHECK(length(sealed)=byte_count));
CREATE TABLE IF NOT EXISTS history_session (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1), number INTEGER NOT NULL DEFAULT 0, id TEXT,
  confirmed INTEGER NOT NULL DEFAULT 0, activity REAL NOT NULL DEFAULT 0, writer_pid INTEGER, writer_process TEXT);
INSERT OR IGNORE INTO history_session(singleton) VALUES(1);
CREATE TABLE IF NOT EXISTS note_files (
  task_id INTEGER NOT NULL, path TEXT NOT NULL, contents TEXT NOT NULL, touched REAL NOT NULL,
  PRIMARY KEY(task_id, path));
PRAGMA user_version=2;
"""


@dataclass
class TaskRecord:
    id: int
    title: str = ""
    state: str = "active"  # active | queued | done
    request: str = ""
    created: float = 0.0
    changed: float = 0.0
    activated: float = 0.0
    deactivated: float = 0.0
    last_accessed: float = 0.0
    hidden: bool = False
    source: str = "user"
    submission_id: str = ""
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "state": self.state,
            "request": self.request,
            "created": self.created,
            "changed": self.changed,
            "activated": self.activated,
            "deactivated": self.deactivated,
            "last_accessed": self.last_accessed,
            "hidden": self.hidden,
            "source": self.source,
        }
        if self.submission_id:
            d["submission_id"] = self.submission_id
        if self.reason:
            d["reason"] = self.reason
        return d


class TaskStoreError(Exception):
    pass


def _locked(method):
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)

    return wrapper


class TaskStore:
    """SQLite-backed task store."""

    def __init__(self, path: "str | Path" = ":memory:"):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA_V2)
        self.conn.commit()

    @_locked
    def close(self) -> None:
        self.conn.close()

    # State
    @_locked
    def revision(self) -> int:
        return int(
            self.conn.execute(
                "SELECT revision FROM state WHERE singleton=1"
            ).fetchone()[0]
        )

    def _bump_state(
        self, update_id: str = "", next_task_id: Optional[int] = None
    ) -> int:
        row = self.conn.execute(
            "SELECT revision, next_task_id FROM state WHERE singleton=1"
        ).fetchone()
        rev = int(row["revision"]) + 1
        nid = row["next_task_id"] if next_task_id is None else next_task_id
        self.conn.execute(
            "UPDATE state SET revision=?, last_update_id=?, next_task_id=? WHERE singleton=1",
            (rev, update_id or uuid.uuid4().hex, nid),
        )
        return rev

    @_locked
    def next_task_id(self) -> int:
        return int(
            self.conn.execute(
                "SELECT next_task_id FROM state WHERE singleton=1"
            ).fetchone()[0]
        )

    # Tasks
    @_locked
    def create_task(
        self,
        title: str = "",
        request: str = "",
        state: str = "active",
        source: str = "user",
        submission_id: str = "",
    ) -> TaskRecord:
        now = time.time()
        tid = self.next_task_id()
        rec = TaskRecord(
            id=tid,
            title=title or request[:80],
            state=state,
            request=request,
            created=now,
            changed=now,
            last_accessed=now,
            source=source,
            submission_id=submission_id or uuid.uuid4().hex,
        )
        if state == "active":
            rec.activated = now
        blob = json.dumps(rec.to_dict()).encode("utf-8")
        self.conn.execute(
            "INSERT INTO tasks(id, record, wire_bytes) VALUES(?,?,?)",
            (tid, blob, len(blob)),
        )
        self._bump_state(next_task_id=tid + 1)
        self.conn.commit()
        return rec

    @_locked
    def get_task(self, task_id: int) -> Optional[TaskRecord]:
        row = self.conn.execute(
            "SELECT record FROM tasks WHERE id=?", (task_id,)
        ).fetchone()
        if row is None:
            return None
        return self._record_from_blob(row["record"])

    @staticmethod
    def _record_from_blob(blob: bytes | str) -> TaskRecord:
        if isinstance(blob, bytes):
            blob = blob.decode("utf-8")
        d = json.loads(blob)
        return TaskRecord(
            id=int(d.get("id", 0)),
            title=d.get("title", ""),
            state=d.get("state", "active"),
            request=d.get("request", ""),
            created=float(d.get("created", 0)),
            changed=float(d.get("changed", 0)),
            activated=float(d.get("activated", 0)),
            deactivated=float(d.get("deactivated", 0)),
            last_accessed=float(d.get("last_accessed", 0)),
            hidden=bool(d.get("hidden", False)),
            source=d.get("source", "user"),
            submission_id=d.get("submission_id", ""),
            reason=d.get("reason", ""),
        )

    @_locked
    def list_tasks(self, include_hidden: bool = False) -> list[TaskRecord]:
        rows = self.conn.execute("SELECT record FROM tasks ORDER BY id").fetchall()
        out = [self._record_from_blob(r["record"]) for r in rows]
        return [t for t in out if include_hidden or not t.hidden]

    @_locked
    def save_task(self, rec: TaskRecord) -> TaskRecord:
        rec.changed = time.time()
        rec.last_accessed = rec.changed
        blob = json.dumps(rec.to_dict()).encode("utf-8")
        self.conn.execute(
            "UPDATE tasks SET record=?, wire_bytes=? WHERE id=?",
            (blob, len(blob), rec.id),
        )
        self._bump_state()
        self.conn.commit()
        return rec

    @_locked
    def activate_task(self, task_id: int) -> TaskRecord:
        rec = self.get_task(task_id)
        if rec is None:
            raise TaskStoreError(f"Invalid task ID {task_id}.")
        now = time.time()
        for other in self.list_tasks():
            if other.state == "active" and other.id != task_id:
                other.state = "queued"
                other.deactivated = now
                self._write_task(other)
        rec.state = "active"
        rec.activated = now
        rec.hidden = False
        return self.save_task(rec)

    @_locked
    def dismiss_task(self, task_id: int, reason: str = "") -> TaskRecord:
        rec = self.get_task(task_id)
        if rec is None:
            raise TaskStoreError(f"Invalid task ID {task_id}.")
        rec.state = "done"
        rec.deactivated = time.time()
        rec.hidden = True
        rec.reason = reason or rec.reason
        return self.save_task(rec)

    @_locked
    def finish_task(self, task_id: int, reason: str = "") -> TaskRecord:
        rec = self.get_task(task_id)
        if rec is None:
            raise TaskStoreError(f"Invalid task ID {task_id}.")
        rec.state = "done"
        rec.deactivated = time.time()
        rec.reason = reason or rec.reason
        return self.save_task(rec)

    @_locked
    def delete_task(self, task_id: int) -> None:
        self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self._bump_state()
        self.conn.commit()

    def _write_task(self, rec: TaskRecord) -> None:
        blob = json.dumps(rec.to_dict()).encode("utf-8")
        self.conn.execute(
            "UPDATE tasks SET record=?, wire_bytes=? WHERE id=?",
            (blob, len(blob), rec.id),
        )

    # Notes
    @_locked
    def set_note(self, task_id: int, path: str, contents: str) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO note_files(task_id, path, contents, touched) VALUES(?,?,?,?)",
            (task_id, path, contents, time.time()),
        )
        self.conn.commit()

    @_locked
    def get_note(self, task_id: int, path: str) -> Optional[str]:
        row = self.conn.execute(
            "SELECT contents FROM note_files WHERE task_id=? AND path=?",
            (task_id, path),
        ).fetchone()
        return row["contents"] if row else None

    @_locked
    def list_notes(self, task_id: Optional[int] = None) -> list[dict[str, Any]]:
        if task_id is None:
            rows = self.conn.execute(
                "SELECT task_id, path, touched FROM note_files ORDER BY task_id, path"
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT task_id, path, touched FROM note_files WHERE task_id=? ORDER BY path",
                (task_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    @_locked
    def delete_note(self, task_id: int, path: str) -> None:
        self.conn.execute(
            "DELETE FROM note_files WHERE task_id=? AND path=?", (task_id, path)
        )
        self.conn.commit()

    @_locked
    def clear_memory(self) -> None:
        """Clear saved permanent memory (task_id 0 notes)."""
        self.conn.execute("DELETE FROM note_files WHERE task_id=0")
        self.conn.commit()

    # History
    @_locked
    def append_history(
        self, kind: str, record: dict[str, Any], retention_seconds: float = 30 * 86400
    ) -> str:
        now = time.time()
        item_id = self._next_item_id()
        row = self.conn.execute(
            "SELECT revision FROM history_items WHERE id=?", (item_id,)
        ).fetchone()
        rev = (row["revision"] + 1) if row else 1
        blob = json.dumps(record).encode("utf-8")
        self.conn.execute(
            "INSERT OR REPLACE INTO history_items(id, kind, created, expires_at, revision, record) "
            "VALUES(?,?,?,?,?,?)",
            (item_id, kind, now, now + retention_seconds, rev, blob),
        )
        self.conn.commit()
        return item_id

    def _next_item_id(self) -> str:
        sess = self.conn.execute(
            "SELECT id FROM history_session WHERE singleton=1"
        ).fetchone()
        sid = sess["id"] if sess and sess["id"] else "session1"
        count = self.conn.execute("SELECT COUNT(*) FROM history_items").fetchone()[0]
        return f"{sid}/window0/item{count + 1:06d}"

    @_locked
    def history(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT id, kind, created, record FROM history_items ORDER BY created"
        ).fetchall()
        out = []
        for r in rows:
            try:
                rec = json.loads(
                    r["record"].decode("utf-8")
                    if isinstance(r["record"], bytes)
                    else r["record"]
                )
            except Exception:
                rec = {}
            out.append(
                {
                    "id": r["id"],
                    "kind": r["kind"],
                    "created": r["created"],
                    "record": rec,
                }
            )
        return out

    # Snapshot

    @_locked
    def snapshot(self) -> dict[str, Any]:
        return {
            "revision": self.revision(),
            "next_task_id": self.next_task_id(),
            "tasks": [t.to_dict() for t in self.list_tasks(include_hidden=True)],
            "history": self.history(),
            "notes": self.list_notes(),
        }
