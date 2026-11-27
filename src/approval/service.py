from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


class ApprovalService:
    """Durable, single-use approval decisions consumed by the executor."""

    def __init__(self, database: Path) -> None:
        database.parent.mkdir(parents=True, exist_ok=True)
        self.database = database
        self._lock = threading.Lock()
        with self._connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY, task_id TEXT NOT NULL, command TEXT NOT NULL,
                    categories TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL,
                    created_at TEXT NOT NULL, decided_at TEXT, decided_by TEXT,
                    consumed_at TEXT
                )
            """)

    def request(
        self, task_id: str, command: str, categories: tuple[str, ...], reason: str
    ) -> dict[str, Any]:
        request_id = uuid.uuid4().hex
        created = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as con:
            con.execute(
                "INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL)",
                (
                    request_id,
                    task_id,
                    command,
                    json.dumps(categories),
                    reason,
                    ApprovalStatus.PENDING.value,
                    created,
                ),
            )
        return self.get(request_id)

    def decide(self, request_id: str, approved: bool, actor: str) -> dict[str, Any]:
        if not actor.strip() or len(actor) > 120:
            raise ValueError("a bounded non-empty actor is required")
        status = ApprovalStatus.APPROVED if approved else ApprovalStatus.DENIED
        with self._lock, self._connect() as con:
            changed = con.execute(
                "UPDATE approvals SET status=?, decided_at=?, decided_by=? WHERE id=? AND status=?",
                (
                    status.value,
                    datetime.now(timezone.utc).isoformat(),
                    actor,
                    request_id,
                    ApprovalStatus.PENDING.value,
                ),
            ).rowcount
        if changed != 1:
            raise ValueError("approval is missing or already decided")
        return self.get(request_id)

    def consume(self, request_id: str, task_id: str, command: str) -> bool:
        """Atomically consume an approval bound to the exact task and command."""
        with self._lock, self._connect() as con:
            changed = con.execute(
                "UPDATE approvals SET consumed_at=? WHERE id=? AND task_id=? AND command=? AND status=? AND consumed_at IS NULL",
                (
                    datetime.now(timezone.utc).isoformat(),
                    request_id,
                    task_id,
                    command,
                    ApprovalStatus.APPROVED.value,
                ),
            ).rowcount
        return changed == 1

    def get(self, request_id: str) -> dict[str, Any]:
        with self._connect() as con:
            con.row_factory = sqlite3.Row
            row = con.execute("SELECT * FROM approvals WHERE id=?", (request_id,)).fetchone()
        if row is None:
            raise KeyError(request_id)
        result = dict(row)
        result["categories"] = json.loads(result["categories"])
        return result

    def list_pending(self) -> list[dict[str, Any]]:
        with self._connect() as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                "SELECT * FROM approvals WHERE status=? ORDER BY created_at",
                (ApprovalStatus.PENDING.value,),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["categories"] = json.loads(item["categories"])
            result.append(item)
        return result

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.database, timeout=10)
        con.execute("PRAGMA journal_mode=WAL")
        return con
