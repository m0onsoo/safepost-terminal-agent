from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from src.agent.planner import ModelClient, SYSTEM_PROMPT
from src.agent.verifier import observation, verification_passed
from src.approval.service import ApprovalService, ApprovalStatus
from src.sandbox.executor import Executor
from src.security.policy import CommandPolicy, Decision
from src.storage.traces import TraceStore
from src.tools.files import FileTool


class WorkflowStatus(str, Enum):
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass
class TaskState:
    task_id: str
    instruction: str
    workspace: Path
    model_label: str = "base"
    status: WorkflowStatus = WorkflowStatus.RUNNING
    messages: list[dict[str, str]] = field(default_factory=list)
    plan: tuple[str, ...] = ()
    step: int = 0
    pending_approval_id: str | None = None
    pending_command: str | None = None
    pending_purpose: str | None = None
    needs_replan: bool = False
    verified: bool = False
    verification_command: str | None = None
    final_message: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


class AgentWorkflow:
    def __init__(
        self,
        model: ModelClient,
        executor: Executor,
        approvals: ApprovalService,
        traces: TraceStore,
        max_steps: int = 20,
    ) -> None:
        self.model = model
        self.executor = executor
        self.approvals = approvals
        self.traces = traces
        self.max_steps = max_steps

    def start(self, state: TaskState) -> TaskState:
        state.workspace.mkdir(parents=True, exist_ok=True)
        state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": state.instruction},
        ]
        self.traces.append(
            state.task_id,
            "task_started",
            {
                "instruction": state.instruction,
                "max_steps": self.max_steps,
                "model_label": state.model_label,
            },
        )
        return self._advance(state)

    def resume(self, state: TaskState) -> TaskState:
        if (
            state.status is not WorkflowStatus.WAITING_APPROVAL
            or not state.pending_approval_id
            or not state.pending_command
        ):
            raise ValueError("task is not waiting for approval")
        approval = self.approvals.get(state.pending_approval_id)
        if approval["status"] == ApprovalStatus.PENDING.value:
            return state
        if approval["status"] == ApprovalStatus.DENIED.value:
            self.traces.append(
                state.task_id,
                "approval_denied",
                {"approval_id": state.pending_approval_id, "command": state.pending_command},
            )
            state.messages.append(
                {
                    "role": "user",
                    "content": f"Human denied the proposed command: {state.pending_command}. Revise the plan safely.",
                }
            )
            state.needs_replan = True
        else:
            self.traces.append(
                state.task_id,
                "approval_granted",
                {"approval_id": state.pending_approval_id, "command": state.pending_command},
            )
            self._execute(
                state,
                state.pending_command,
                state.pending_purpose or "act",
                state.pending_approval_id,
            )
        state.pending_approval_id = state.pending_command = state.pending_purpose = None
        state.status = WorkflowStatus.RUNNING
        return self._advance(state)

    def _advance(self, state: TaskState) -> TaskState:
        while state.status is WorkflowStatus.RUNNING and state.step < self.max_steps:
            state.step += 1
            try:
                turn = self.model.next_turn(state.messages)
            except Exception as exc:
                self.traces.append(
                    state.task_id, "model_error", {"type": type(exc).__name__, "message": str(exc)}
                )
                state.messages.append(
                    {
                        "role": "user",
                        "content": f"Your previous response was invalid: {exc}. Return the required JSON only.",
                    }
                )
                continue
            state.input_tokens += turn.input_tokens
            state.output_tokens += turn.output_tokens
            event = (
                "plan_created"
                if not state.plan
                else ("plan_revised" if turn.plan != state.plan else "plan_reaffirmed")
            )
            self.traces.append(
                state.task_id,
                event,
                {"step": state.step, "plan": turn.plan, "summary": turn.summary},
            )
            if state.needs_replan and turn.plan == state.plan:
                state.messages.append(
                    {
                        "role": "user",
                        "content": "The last action failed or was denied. Change the plan before acting again.",
                    }
                )
                self.traces.append(
                    state.task_id, "replan_rejected", {"reason": "plan unchanged after failure"}
                )
                continue
            state.plan = turn.plan
            state.needs_replan = False
            action = turn.action
            if action["kind"] == "final":
                if not state.verified:
                    state.messages.append(
                        {
                            "role": "user",
                            "content": "Final answer rejected: run a verification command successfully first.",
                        }
                    )
                    self.traces.append(
                        state.task_id, "final_rejected", {"reason": "no successful verification"}
                    )
                    continue
                return self._complete(state, action["message"], "model_final")
            if action["kind"] == "file":
                try:
                    output = FileTool(state.workspace).apply(action)
                    already_applied = output.startswith("replacement already applied")
                    changed = action["op"] in {"write", "replace"} and not already_applied
                    if changed:
                        state.verified = False
                        state.verification_command = None
                    self.traces.append(
                        state.task_id,
                        "file_operation",
                        {"op": action["op"], "path": action["path"], "outcome": output},
                    )
                    state.messages.append(
                        {
                            "role": "assistant",
                            "content": f"Proposed file operation: {action['op']} {action['path']}",
                        }
                    )
                    state.messages.append({"role": "user", "content": output})
                    if already_applied and state.verified:
                        self.traces.append(
                            state.task_id,
                            "convergence_detected",
                            {
                                "reason": "verified workspace followed by idempotent edit",
                                "path": action["path"],
                                "verification_command": state.verification_command,
                            },
                        )
                        message = (
                            f"Task verified by `{state.verification_command}`; the requested "
                            "edit was already applied and made no further workspace change."
                        )
                        return self._complete(state, message, "verified_idempotent_edit")
                except (ValueError, PermissionError, OSError) as exc:
                    self.traces.append(
                        state.task_id,
                        "file_operation_failed",
                        {"op": action["op"], "path": action["path"], "reason": str(exc)},
                    )
                    state.messages.append(
                        {
                            "role": "user",
                            "content": f"File operation failed: {exc}. Revise the plan.",
                        }
                    )
                    state.needs_replan = True
                    state.verified = False
                    state.verification_command = None
                continue
            command, purpose = action["command"], action["purpose"]
            policy = CommandPolicy(state.workspace).evaluate(command)
            self.traces.append(
                state.task_id,
                "policy_decision",
                {
                    "command": command,
                    "decision": policy.decision.value,
                    "reason": policy.reason,
                    "categories": policy.categories,
                },
            )
            if policy.decision is Decision.DENY:
                state.messages.append(
                    {
                        "role": "user",
                        "content": f"Policy denied command `{command}`: {policy.reason}. Revise safely.",
                    }
                )
                state.needs_replan = True
                continue
            if policy.decision is Decision.REQUIRE_APPROVAL:
                approval = self.approvals.request(
                    state.task_id, command, policy.categories, policy.reason
                )
                state.pending_approval_id = approval["id"]
                state.pending_command = command
                state.pending_purpose = purpose
                state.status = WorkflowStatus.WAITING_APPROVAL
                self.traces.append(
                    state.task_id,
                    "approval_requested",
                    {
                        "approval_id": approval["id"],
                        "command": command,
                        "categories": policy.categories,
                    },
                )
                return state
            self._execute(state, command, purpose)
        if state.status is WorkflowStatus.RUNNING:
            state.status = WorkflowStatus.FAILED
            self.traces.append(
                state.task_id, "task_failed", {"reason": "step limit", "steps": state.step}
            )
        return state

    def _complete(self, state: TaskState, message: str, reason: str) -> TaskState:
        state.status = WorkflowStatus.SUCCEEDED
        state.final_message = message
        self.traces.append(
            state.task_id,
            "task_completed",
            {
                "message": state.final_message,
                "reason": reason,
                "steps": state.step,
                "input_tokens": state.input_tokens,
                "output_tokens": state.output_tokens,
            },
        )
        return state

    def _execute(
        self, state: TaskState, command: str, purpose: str, approval_id: str | None = None
    ) -> None:
        try:
            prior_verified = state.verified
            prior_verification_command = state.verification_command
            result = self.executor.execute(state.task_id, command, state.workspace, approval_id)
            self.traces.append(
                state.task_id,
                "command_observed",
                {"command": command, "purpose": purpose, **result.to_dict()},
            )
            state.messages.append(
                {"role": "assistant", "content": f"Proposed {purpose} command: {command}"}
            )
            state.messages.append({"role": "user", "content": observation(result)})
            passed = verification_passed(result)
            if purpose == "verify":
                state.verified = passed
                state.verification_command = command if passed else None
                self.traces.append(
                    state.task_id,
                    "verification",
                    {"command": command, "passed": passed, "exit_code": result.exit_code},
                )
            elif not (
                prior_verified and command == prior_verification_command and passed
            ):
                state.verified = False
                state.verification_command = None
            if not passed:
                state.needs_replan = True
                state.verified = False
                state.verification_command = None
        except PermissionError as exc:
            self.traces.append(
                state.task_id, "execution_denied", {"command": command, "reason": str(exc)}
            )
            state.messages.append(
                {"role": "user", "content": f"Execution denied: {exc}. Revise the plan."}
            )
            state.needs_replan = True
            state.verified = False
            state.verification_command = None
