from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(?:api[_-]?key|token|password|secret)\b\s*[:=]\s*[^\s,;]+"),
    re.compile(r"\b(?:sk|hf)_[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----.*?-----END [A-Z ]+PRIVATE KEY-----", re.S),
)


def redact(value: str) -> str:
    result = value
    for pattern in _SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {str(key): _redact_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(item) for item in value]
    return value


class TraceStore:
    """Append-only per-task JSONL traces with redaction and hash chaining."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def append(self, task_id: str, event: str, payload: dict[str, Any]) -> dict[str, Any]:
        # Redact values before serialization so pattern matching can never
        # consume JSON quoting or structural characters.
        safe_payload = _redact_value(payload)
        path = self.path_for(task_id)
        with self._lock:
            previous = self._last_hash(path)
            record = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "task_id": task_id,
                "event": event,
                "payload": safe_payload,
                "previous_hash": previous,
            }
            canonical = json.dumps(
                record, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            record["hash"] = hashlib.sha256(canonical.encode()).hexdigest()
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                os.write(fd, (json.dumps(record, ensure_ascii=False) + "\n").encode())
                os.fsync(fd)
            finally:
                os.close(fd)
        return record

    def read(self, task_id: str) -> list[dict[str, Any]]:
        path = self.path_for(task_id)
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]

    def path_for(self, task_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task_id):
            raise ValueError("invalid task id")
        return self.root / f"{task_id}.jsonl"

    @staticmethod
    def _last_hash(path: Path) -> str | None:
        if not path.exists() or path.stat().st_size == 0:
            return None
        with path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            end = handle.tell()
            pos = end - 1
            while pos >= 0:
                handle.seek(pos)
                if handle.read(1) == b"\n" and pos != end - 1:
                    pos += 1
                    break
                pos -= 1
            handle.seek(max(pos, 0))
            line = handle.readline()
        return json.loads(line)["hash"] if line else None
