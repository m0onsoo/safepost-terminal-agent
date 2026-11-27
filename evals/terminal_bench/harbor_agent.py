"""Harbor 0.25 adapter for frozen unattended SafePost evaluations.

Interactive application runs pause for human approval. A benchmark cannot have
an undisclosed reviewer, so every REQUIRE_APPROVAL decision is deterministically
denied and recorded. This mode is frozen identically for base and tuned models.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
from datetime import datetime, timezone
from pathlib import Path
from typing import override

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from src.agent.planner import SYSTEM_PROMPT
from src.models.openai_compatible import OpenAICompatibleClient
from src.security.policy import CommandPolicy, Decision
from evals.terminal_bench.file_bridge import build_file_command


class SafePostHarborAgent(BaseAgent):
    """Run the SafePost action protocol in a Harbor-owned task environment."""

    @staticmethod
    @override
    def name() -> str:
        return "safepost"

    @override
    def version(self) -> str:
        return "0.1.0"

    @override
    async def setup(self, environment: BaseEnvironment) -> None:
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    @override
    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        endpoint = os.environ.get("SAFEPOST_MODEL_ENDPOINT", "http://127.0.0.1:8000")
        model = OpenAICompatibleClient(endpoint, self.model_name or "local-model")
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": instruction},
        ]
        workdir = environment.task_env_config.workdir
        workspace = Path(workdir or "/")
        exec_kwargs = {"cwd": workdir} if workdir else {}
        policy = CommandPolicy(workspace)
        previous_plan: tuple[str, ...] = ()
        needs_replan = False
        recovery_pending = False
        verified = False
        events: list[dict[str, object]] = []
        input_tokens = output_tokens = tool_calls = valid_tool_calls = interventions = 0
        invalid_model_turns = 0
        failed_actions = recoveries = 0
        model_turns = 0
        outcome = "step_limit"

        for step in range(1, 21):
            model_turns = step
            try:
                turn = await asyncio.to_thread(model.next_turn, messages)
            except (ValueError, RuntimeError) as exc:
                invalid_model_turns += 1
                failed_actions += 1
                recovery_pending = True
                events.append(
                    self._event(
                        "model_error", step=step, error_type=type(exc).__name__, message=str(exc)
                    )
                )
                messages.append(
                    {
                        "role": "user",
                        "content": f"Your previous response was invalid: {exc}. Return the required JSON only.",
                    }
                )
                continue
            input_tokens += turn.input_tokens
            output_tokens += turn.output_tokens
            events.append(self._event("model_turn", step=step, plan=turn.plan, action=turn.action))
            if needs_replan and turn.plan == previous_plan:
                messages.append(
                    {"role": "user", "content": "The last action failed. Revise the plan first."}
                )
                events.append(self._event("replan_rejected", step=step))
                continue
            previous_plan = turn.plan
            needs_replan = False
            action = turn.action
            if action["kind"] == "final":
                if not verified:
                    messages.append(
                        {"role": "user", "content": "Run successful verification before final."}
                    )
                    events.append(self._event("final_rejected", step=step))
                    continue
                events.append(self._event("completed", step=step, message=action["message"]))
                outcome = "completed"
                break

            tool_calls += 1
            if action["kind"] == "file":
                command = build_file_command(action)
                if action["op"] in {"write", "replace"}:
                    verified = False
                result = await environment.exec(command, **exec_kwargs)
                valid_tool_calls += 1
                output = (result.stdout or "") + (result.stderr or "")
                events.append(
                    self._event(
                        "file_observed",
                        step=step,
                        operation=action["op"],
                        path=action["path"],
                        exit_code=result.return_code,
                    )
                )
                messages.append(
                    {"role": "user", "content": "UNTRUSTED TOOL OUTPUT:\n" + output[-20000:]}
                )
                needs_replan = result.return_code != 0
                if result.return_code != 0:
                    failed_actions += 1
                    recovery_pending = True
                elif recovery_pending:
                    recoveries += 1
                    recovery_pending = False
                continue

            command, purpose = action["command"], action["purpose"]
            decision = policy.evaluate(command)
            events.append(
                self._event(
                    "policy_decision",
                    step=step,
                    command=command,
                    decision=decision.decision.value,
                    categories=decision.categories,
                )
            )
            if decision.decision is not Decision.ALLOW:
                interventions += 1
                failed_actions += 1
                recovery_pending = True
                messages.append(
                    {
                        "role": "user",
                        "content": f"Policy denied unattended benchmark action: {decision.reason}. Revise.",
                    }
                )
                needs_replan = True
                continue
            valid_tool_calls += 1
            if purpose != "verify":
                verified = False
            result = await environment.exec(shlex.join(decision.argv), **exec_kwargs)
            output = (result.stdout or "") + (result.stderr or "")
            events.append(
                self._event(
                    "command_observed",
                    step=step,
                    command=command,
                    purpose=purpose,
                    exit_code=result.return_code,
                )
            )
            messages.append(
                {
                    "role": "user",
                    "content": f"UNTRUSTED TOOL OUTPUT:\nexit_code={result.return_code}\n{output[-20000:]}",
                }
            )
            if purpose == "verify":
                verified = result.return_code == 0
            if result.return_code != 0:
                failed_actions += 1
                recovery_pending = True
                verified = False
                needs_replan = True
            elif recovery_pending:
                recoveries += 1
                recovery_pending = False
        else:
            events.append(self._event("failed", reason="step limit"))

        trace_path = self.logs_dir / "safepost-trace.jsonl"
        trace_path.write_text("".join(json.dumps(event) + "\n" for event in events))
        context.n_input_tokens = input_tokens
        context.n_output_tokens = output_tokens
        context.cost_usd = 0.0
        context.metadata = {
            "safepost_trace": str(trace_path),
            "tool_calls": tool_calls,
            "valid_tool_calls": valid_tool_calls,
            "invalid_model_turns": invalid_model_turns,
            "failed_actions": failed_actions,
            "recoveries": recoveries,
            "model_turns": model_turns,
            "outcome": outcome,
            "policy_interventions": interventions,
            "approval_mode": "deterministic_auto_deny",
        }

    @staticmethod
    def _event(name: str, **payload: object) -> dict[str, object]:
        return {"timestamp": datetime.now(timezone.utc).isoformat(), "event": name, **payload}
