# Reference: task store schema

SQLite schema (`scubadive.store.SCHEMA_V2`) and task record fields.

## `TaskRecord`

| Field | Default |
| --- | --- |
| `id` | `(required)` |
| `title` | `''` |
| `state` | `'active'` |
| `request` | `''` |
| `created` | `0.0` |
| `changed` | `0.0` |
| `activated` | `0.0` |
| `deactivated` | `0.0` |
| `last_accessed` | `0.0` |
| `hidden` | `False` |
| `source` | `'user'` |
| `submission_id` | `''` |
| `reason` | `''` |

## SQL

```sql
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
```

## Notes on operations

- `create_task` assigns the next id from `state.next_task_id` and bumps `state.revision`.
- `activate_task` queues any other active task, marks the target active and unhidden.
- `dismiss_task` sets state `done`, `hidden=True`; `finish_task` sets `done` without hiding.
- All public methods hold a re-entrant lock, so a store can be shared across threads.
- History ids follow `<session>/window0/itemNNNNNN`, starting at `item000001`.
- Note paths used by the app convention: `memory.md`, `preferences.md` at task id 0
  (permanent memory), `task1/notes.md` style for task notes.
