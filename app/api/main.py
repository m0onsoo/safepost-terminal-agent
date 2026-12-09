from __future__ import annotations

import asyncio
import os
import shutil
import threading
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.agent.workflow import AgentWorkflow, TaskState
from src.approval.service import ApprovalService
from src.models.openai_compatible import OpenAICompatibleClient
from src.sandbox.executor import DockerExecutor
from src.storage.traces import TraceStore


DATA_ROOT = Path(os.getenv("SAFEPOST_DATA_ROOT", "/data")).resolve()
WORKSPACE_ROOT = Path(os.getenv("SAFEPOST_WORKSPACE_ROOT", "/task-workspaces")).resolve()
MODEL_ENDPOINT = os.getenv("SAFEPOST_MODEL_ENDPOINT", "http://model:8000")
MODEL_ALLOWED_HOST = os.getenv("SAFEPOST_MODEL_ALLOWED_HOST") or None
MODEL_API_KEY_FILE = os.getenv("SAFEPOST_MODEL_API_KEY_FILE")
BASE_MODEL_NAME = os.getenv("SAFEPOST_BASE_MODEL_NAME", "Qwen/Qwen3-4B-Instruct-2507")
SFT_MODEL_NAME = os.getenv("SAFEPOST_SFT_MODEL_NAME", "safepost-sft")
TASK_IMAGE = os.getenv("SAFEPOST_TASK_IMAGE", "safepost-task:latest")
INLINE_TASKS = os.getenv("SAFEPOST_INLINE_TASKS", "0") == "1"


class TaskRequest(BaseModel):
    instruction: str = Field(min_length=3, max_length=8000)
    model: Literal["base", "sft"] = "base"
    demo_fixture: bool = False


class DecisionRequest(BaseModel):
    approved: bool
    actor: str = Field(min_length=1, max_length=120)


class _RateLimiter:
    def __init__(self, limit: int = 30, window: int = 60) -> None:
        self.limit, self.window = limit, window
        self.events: dict[str, deque[float]] = defaultdict(deque)
        self.lock = threading.Lock()

    def permit(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            q = self.events[key]
            while q and q[0] < now - self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True


class TaskService:
    def __init__(self) -> None:
        DATA_ROOT.mkdir(parents=True, exist_ok=True)
        WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
        self.approvals = ApprovalService(DATA_ROOT / "approvals.sqlite3")
        self.traces = TraceStore(DATA_ROOT / "traces")
        key_file = Path(MODEL_API_KEY_FILE) if MODEL_API_KEY_FILE else None
        self.model = OpenAICompatibleClient(
            MODEL_ENDPOINT,
            BASE_MODEL_NAME,
            allowed_remote_host=MODEL_ALLOWED_HOST,
            api_key_file=key_file,
        )
        self.sft_model = OpenAICompatibleClient(
            MODEL_ENDPOINT,
            SFT_MODEL_NAME,
            allowed_remote_host=MODEL_ALLOWED_HOST,
            api_key_file=key_file,
        )
        self.tasks: dict[str, tuple[TaskState, AgentWorkflow]] = {}
        self.lock = threading.Lock()

    def create(
        self, instruction: str, model_label: str = "base", demo_fixture: bool = False
    ) -> TaskState:
        task_id = uuid.uuid4().hex
        workspace = WORKSPACE_ROOT / task_id
        if demo_fixture:
            shutil.copytree(Path(__file__).parents[1] / "demo_fixture", workspace)
        executor = DockerExecutor(workspace, self.approvals, TASK_IMAGE)
        model = self.model if model_label == "base" else self.sft_model
        workflow = AgentWorkflow(model, executor, self.approvals, self.traces)
        state = TaskState(task_id, instruction, workspace, model_label=model_label)
        with self.lock:
            self.tasks[task_id] = (state, workflow)
        return workflow.start(state)

    def resume(self, task_id: str) -> TaskState:
        try:
            state, workflow = self.tasks[task_id]
        except KeyError as exc:
            raise KeyError("task state is not active; trace remains available") from exc
        return workflow.resume(state)

    def summary(self, state: TaskState) -> dict[str, object]:
        return {
            "task_id": state.task_id,
            "status": state.status.value,
            "model": state.model_label,
            "step": state.step,
            "plan": state.plan,
            "pending_approval_id": state.pending_approval_id,
            "final_message": state.final_message,
            "input_tokens": state.input_tokens,
            "output_tokens": state.output_tokens,
        }


app = FastAPI(title="SafePost Terminal Agent", version="0.1.0", docs_url="/api/docs")
service = TaskService()
limiter = _RateLimiter()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    # The browser intentionally polls approval and trace GET routes. Limit only
    # state-changing calls so normal observation cannot exhaust its own budget.
    client = request.client.host if request.client else "unknown"
    mutating = request.method in {"POST", "PUT", "PATCH", "DELETE"}
    if request.url.path.startswith("/api/") and mutating and not limiter.permit(client):
        from fastapi.responses import JSONResponse

        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
    return await call_next(request)


@app.get("/health")
async def health() -> dict[str, str]:
    probe = DATA_ROOT / ".health"
    probe.touch(exist_ok=True)
    return {"status": "ok", "storage": "writable"}


@app.post("/api/tasks")
async def create_task(body: TaskRequest) -> dict[str, object]:
    if INLINE_TASKS:
        state = service.create(body.instruction, body.model, body.demo_fixture)
    else:
        state = await asyncio.to_thread(
            service.create, body.instruction, body.model, body.demo_fixture
        )
    return service.summary(state)


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str) -> dict[str, object]:
    if task_id in service.tasks:
        return service.summary(service.tasks[task_id][0])
    trace = service.traces.read(task_id)
    if not trace:
        raise HTTPException(404, "task not found")
    return {"task_id": task_id, "status": "trace_only", "events": len(trace)}


@app.get("/api/tasks/{task_id}/trace")
async def get_trace(task_id: str) -> list[dict[str, object]]:
    return service.traces.read(task_id)


@app.get("/api/approvals")
async def pending_approvals() -> list[dict[str, object]]:
    return service.approvals.list_pending()


@app.post("/api/approvals/{approval_id}")
async def decide(approval_id: str, body: DecisionRequest) -> dict[str, object]:
    try:
        if INLINE_TASKS:
            approval = service.approvals.decide(approval_id, body.approved, body.actor)
            state = service.resume(approval["task_id"])
        else:
            approval = await asyncio.to_thread(
                service.approvals.decide, approval_id, body.approved, body.actor
            )
            state = await asyncio.to_thread(service.resume, approval["task_id"])
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"approval": approval, "task": service.summary(state)}


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return (Path(__file__).parents[1] / "ui" / "index.html").read_text(encoding="utf-8")


def run() -> None:
    uvicorn.run("app.api.main:app", host="0.0.0.0", port=8080, workers=1)
