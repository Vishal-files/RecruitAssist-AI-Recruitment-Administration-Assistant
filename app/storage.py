"""Transactional SQLite snapshots and event history. Single app process, local use."""
import json
import sqlite3
from pathlib import Path
from threading import RLock
from datetime import datetime, timezone
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL)")
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA secure_delete=ON")
        return db

    def create(self, inputs, mode):
        state = {
            "id": str(uuid4()), "created_at": now(), "updated_at": now(),
            "status": "running", "stage": "parse", "mode": mode, "mode_used": "offline",
            "inputs": inputs, "candidate": {}, "job": {}, "questions": [],
            "warnings": [], "events": [], "review": None, "error": None,
        }
        with self.lock, self.connect() as db:
            db.execute("INSERT INTO runs VALUES (?, ?, ?)", (state["id"], state["created_at"], json.dumps(state, ensure_ascii=False)))
        return state

    def get(self, run_id):
        with self.connect() as db:
            row = db.execute("SELECT payload FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise KeyError("Workflow not found.")
        return json.loads(row[0])

    def save(self, state):
        state["updated_at"] = now()
        with self.lock, self.connect() as db:
            result = db.execute("UPDATE runs SET payload=? WHERE id=?", (json.dumps(state, ensure_ascii=False), state["id"]))
            if not result.rowcount:
                raise KeyError("Workflow not found.")

    def list(self):
        with self.connect() as db:
            rows = db.execute("SELECT payload FROM runs ORDER BY created DESC, rowid DESC").fetchall()
        return [json.loads(row[0]) for row in rows]

    def delete(self, run_id):
        with self.lock, self.connect() as db:
            if not db.execute("DELETE FROM runs WHERE id=?", (run_id,)).rowcount:
                raise KeyError("Workflow not found.")

    def event(self, state, agent, tool, outcome, detail, duration_ms=0):
        state["events"].append({
            "sequence": len(state["events"]) + 1, "at": now(), "agent": agent,
            "tool": tool, "outcome": outcome, "detail": detail, "duration_ms": duration_ms,
        })
        self.save(state)
