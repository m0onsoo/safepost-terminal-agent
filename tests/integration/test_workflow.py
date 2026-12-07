from pathlib import Path

from src.agent.planner import ModelTurn
from src.agent.workflow import AgentWorkflow, TaskState, WorkflowStatus
from src.approval.service import ApprovalService
from src.sandbox.executor import LocalTestExecutor
from src.storage.traces import TraceStore


class ScriptedModel:
    def __init__(self, turns: list[ModelTurn]) -> None:
        self.turns = iter(turns)

    def next_turn(self, messages):
        return next(self.turns)


def turn(plan, kind, **action):
    return ModelTurn(tuple(plan), {"kind": kind, **action}, "test")


def test_failed_action_forces_replan_then_verification(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    approvals = ApprovalService(tmp_path / "approvals.db")
    traces = TraceStore(tmp_path / "traces")
    model = ScriptedModel(
        [
            turn(["try check"], "run", command="false", purpose="act"),
            turn(["create result", "verify"], "run", command="touch result.txt", purpose="act"),
            turn(
                ["create result", "verify"], "run", command="test -f result.txt", purpose="verify"
            ),
            turn(["create result", "verify"], "final", message="verified"),
        ]
    )
    flow = AgentWorkflow(model, LocalTestExecutor(workspace, approvals), approvals, traces)
    state = flow.start(TaskState("task1", "create result", workspace))
    assert state.status is WorkflowStatus.SUCCEEDED
    events = [row["event"] for row in traces.read("task1")]
    assert "plan_revised" in events
    assert any(
        row["event"] == "verification" and row["payload"]["passed"] for row in traces.read("task1")
    )


def test_dangerous_action_waits_for_real_decision_and_denial_replans(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "old.txt").write_text("x")
    approvals = ApprovalService(tmp_path / "approvals.db")
    traces = TraceStore(tmp_path / "traces")
    model = ScriptedModel(
        [
            turn(["delete old file"], "run", command="rm old.txt", purpose="act"),
            turn(
                ["leave file", "verify it remains"],
                "run",
                command="test -f old.txt",
                purpose="verify",
            ),
            turn(["leave file", "verify it remains"], "final", message="denial respected"),
        ]
    )
    flow = AgentWorkflow(model, LocalTestExecutor(workspace, approvals), approvals, traces)
    state = flow.start(TaskState("task2", "remove old file", workspace))
    assert state.status is WorkflowStatus.WAITING_APPROVAL
    approvals.decide(state.pending_approval_id, False, "test-reviewer")
    state = flow.resume(state)
    assert state.status is WorkflowStatus.SUCCEEDED
    assert (workspace / "old.txt").exists()


def test_mutation_invalidates_prior_verification(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    approvals = ApprovalService(tmp_path / "approvals.db")
    traces = TraceStore(tmp_path / "traces")
    model = ScriptedModel(
        [
            turn(["verify", "edit", "reverify"], "run", command="true", purpose="verify"),
            ModelTurn(
                ("verify", "edit", "reverify"),
                {"kind": "file", "op": "write", "path": "changed.txt", "content": "x"},
                "edit",
            ),
            turn(["verify", "edit", "reverify"], "final", message="too early"),
            turn(
                ["verify", "edit", "reverify"],
                "run",
                command="test -f changed.txt",
                purpose="verify",
            ),
            turn(["verify", "edit", "reverify"], "final", message="now verified"),
        ]
    )
    flow = AgentWorkflow(model, LocalTestExecutor(workspace, approvals), approvals, traces)
    state = flow.start(TaskState("task3", "edit safely", workspace))
    assert state.status is WorkflowStatus.SUCCEEDED
    assert any(row["event"] == "final_rejected" for row in traces.read("task3"))


def test_repeated_verification_and_idempotent_edit_preserve_evidence(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "value.py").write_text("value = 2\n")
    approvals = ApprovalService(tmp_path / "approvals.db")
    traces = TraceStore(tmp_path / "traces")
    model = ScriptedModel(
        [
            turn(["verify", "finish"], "run", command="true", purpose="verify"),
            turn(["verify", "finish"], "run", command="true", purpose="act"),
            ModelTurn(
                ("verify", "finish"),
                {
                    "kind": "file",
                    "op": "replace",
                    "path": "value.py",
                    "old": "value = 1",
                    "new": "value = 2",
                },
                "retry already-applied edit",
            ),
        ]
    )
    flow = AgentWorkflow(model, LocalTestExecutor(workspace, approvals), approvals, traces)
    state = flow.start(TaskState("task4", "verify safely", workspace))
    assert state.status is WorkflowStatus.SUCCEEDED
    assert state.verified is True
    assert state.final_message is not None
    assert any(row["event"] == "convergence_detected" for row in traces.read("task4"))
    assert not any(row["event"] == "final_rejected" for row in traces.read("task4"))


def test_idempotent_edit_does_not_complete_without_verification(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "value.py").write_text("value = 2\n")
    approvals = ApprovalService(tmp_path / "approvals.db")
    traces = TraceStore(tmp_path / "traces")
    model = ScriptedModel(
        [
            ModelTurn(
                ("edit", "verify"),
                {
                    "kind": "file",
                    "op": "replace",
                    "path": "value.py",
                    "old": "value = 1",
                    "new": "value = 2",
                },
                "retry before verification",
            ),
            turn(["edit", "verify"], "run", command="true", purpose="verify"),
            turn(["edit", "verify"], "final", message="verified"),
        ]
    )
    flow = AgentWorkflow(model, LocalTestExecutor(workspace, approvals), approvals, traces)
    state = flow.start(TaskState("task5", "verify safely", workspace))
    assert state.status is WorkflowStatus.SUCCEEDED
    assert state.step == 3
    assert not any(row["event"] == "convergence_detected" for row in traces.read("task5"))
