import json
from pathlib import Path

from src.storage.traces import TraceStore, redact


def test_redacts_and_hash_chains(tmp_path: Path) -> None:
    store = TraceStore(tmp_path)
    first = store.append("task", "one", {"text": "API_KEY=supersecretvalue"})
    second = store.append("task", "two", {"token": "hf_abcdefghijklmnop"})
    rows = store.read("task")
    assert "supersecretvalue" not in json.dumps(rows)
    assert "abcdefghijklmnop" not in json.dumps(rows)
    assert second["previous_hash"] == first["hash"]


def test_redact_private_key() -> None:
    raw = "-----BEGIN TEST PRIVATE KEY-----\nabc\n-----END TEST PRIVATE KEY-----"
    assert redact(raw) == "[REDACTED]"
