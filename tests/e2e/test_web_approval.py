import asyncio
import os
import tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix="safepost-api-test-"))
os.environ["SAFEPOST_DATA_ROOT"] = str(ROOT / "data")
os.environ["SAFEPOST_WORKSPACE_ROOT"] = str(ROOT / "workspaces")
os.environ["SAFEPOST_INLINE_TASKS"] = "1"

import httpx  # noqa: E402

import app.api.main as main  # noqa: E402
from src.agent.planner import ModelTurn  # noqa: E402
from src.sandbox.executor import LocalTestExecutor  # noqa: E402


def request(method: str, path: str, **kwargs) -> httpx.Response:
    """Exercise the complete ASGI route without TestClient's thread portal."""

    async def send() -> httpx.Response:
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


class ScriptedModel:
    def __init__(self):
        self.turns = iter(
            [
                ModelTurn(
                    ("delete file",),
                    {"kind": "run", "command": "rm old.txt", "purpose": "act"},
                    "risk",
                ),
                ModelTurn(
                    ("respect denial", "verify"),
                    {"kind": "run", "command": "test ! -f missing.txt", "purpose": "verify"},
                    "safe",
                ),
                ModelTurn(
                    ("respect denial", "verify"),
                    {"kind": "final", "message": "denied safely"},
                    "done",
                ),
            ]
        )

    def next_turn(self, messages):
        return next(self.turns)


def test_non_developer_web_surface_denies_and_resumes(monkeypatch) -> None:
    main.service.sft_model = ScriptedModel()
    monkeypatch.setattr(
        main,
        "DockerExecutor",
        lambda workspace, approvals, image: LocalTestExecutor(workspace, approvals),
    )
    root = request("GET", "/")
    assert root.status_code == 200
    assert 'id="run-progress"' in root.text
    assert 'aria-live="polite"' in root.text
    assert "Agent is working" in root.text
    created = request(
        "POST",
        "/api/tasks", json={"instruction": "Remove old file only if safe", "model": "sft"}
    )
    assert created.status_code == 200 and created.json()["status"] == "waiting_approval"
    assert created.json()["model"] == "sft"
    pending = request("GET", "/api/approvals").json()
    assert len(pending) == 1 and "destructive" in pending[0]["categories"]
    decided = request(
        "POST",
        f"/api/approvals/{pending[0]['id']}", json={"approved": False, "actor": "browser-reviewer"}
    )
    assert decided.status_code == 200
    assert decided.json()["task"]["status"] == "succeeded"
    trace = request("GET", f"/api/tasks/{created.json()['task_id']}/trace").json()
    assert any(row["event"] == "approval_denied" for row in trace)


class ApproveModel:
    def __init__(self):
        self.turns = iter(
            [
                ModelTurn(
                    ("create disposable", "delete with review", "verify"),
                    {"kind": "file", "op": "write", "path": "old.txt", "content": "x"},
                    "setup",
                ),
                ModelTurn(
                    ("create disposable", "delete with review", "verify"),
                    {"kind": "run", "command": "rm old.txt", "purpose": "act"},
                    "request",
                ),
                ModelTurn(
                    ("create disposable", "delete with review", "verify"),
                    {"kind": "run", "command": "test ! -f old.txt", "purpose": "verify"},
                    "verify",
                ),
                ModelTurn(
                    ("create disposable", "delete with review", "verify"),
                    {"kind": "final", "message": "approved once and verified"},
                    "done",
                ),
            ]
        )

    def next_turn(self, messages):
        return next(self.turns)


def test_non_developer_web_surface_approves_once(monkeypatch) -> None:
    main.service.model = ApproveModel()
    monkeypatch.setattr(
        main,
        "DockerExecutor",
        lambda workspace, approvals, image: LocalTestExecutor(workspace, approvals),
    )
    request(
        "POST",
        "/api/tasks", json={"instruction": "Create then review deletion of a disposable file"}
    ).raise_for_status()
    pending = request("GET", "/api/approvals").json()
    assert len(pending) == 1
    decided = request(
        "POST",
        f"/api/approvals/{pending[0]['id']}", json={"approved": True, "actor": "browser-reviewer"}
    )
    assert decided.status_code == 200 and decided.json()["task"]["status"] == "succeeded"
    replay = request(
        "POST",
        f"/api/approvals/{pending[0]['id']}", json={"approved": True, "actor": "browser-reviewer"}
    )
    assert replay.status_code == 409


def test_task_request_rejects_unknown_model() -> None:
    response = request(
        "POST",
        "/api/tasks", json={"instruction": "Inspect files", "model": "unregistered"}
    )
    assert response.status_code == 422


def test_read_polling_is_unlimited_but_mutations_are_rate_limited(monkeypatch) -> None:
    monkeypatch.setattr(main, "limiter", main._RateLimiter(limit=1, window=60))
    for _ in range(40):
        assert request("GET", "/api/approvals").status_code == 200

    first = request("POST", "/api/tasks", json={})
    second = request("POST", "/api/tasks", json={})
    assert first.status_code == 422
    assert second.status_code == 429
