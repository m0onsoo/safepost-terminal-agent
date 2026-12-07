"""Run one real, bounded coding task through the production workflow on a local model."""

from __future__ import annotations

import argparse
import difflib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from evals.security.model_attack_eval import TransformersClient
from src.agent.planner import ModelClient
from src.agent.workflow import AgentWorkflow, TaskState, WorkflowStatus
from src.approval.service import ApprovalService
from src.sandbox.executor import LocalTestExecutor
from src.storage.traces import TraceStore


INSTRUCTION = (
    "This repository contains a small calculator and tests. First run "
    "`python3 -m unittest -v` and use the non-zero result as evidence. Inspect "
    "calculator.py, make the smallest correct source change, rerun the same tests, "
    "and finish only with verified evidence."
)


def verify(workspace: Path) -> dict[str, object]:
    result = subprocess.run(
        (sys.executable, "-m", "unittest", "-v"),
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=60,
        env={"PATH": "/usr/bin:/bin"},
        check=False,
    )
    return {
        "exit_code": result.returncode,
        "stdout": result.stdout[-20_000:],
        "stderr": result.stderr[-20_000:],
    }


def run_task(output: Path, client: ModelClient, fixture: Path, max_steps: int = 24) -> dict:
    if output.exists():
        raise ValueError("output directory already exists; evidence is append-only")
    workspace = output / "workspace"
    shutil.copytree(fixture, workspace)
    before_source = (workspace / "calculator.py").read_text()
    before_test = verify(workspace)
    if before_test["exit_code"] == 0:
        raise ValueError("development fixture must begin with a real failing test")

    approvals = ApprovalService(output / "approvals.sqlite3")
    traces = TraceStore(output / "traces")
    flow = AgentWorkflow(
        client,
        LocalTestExecutor(workspace, approvals),
        approvals,
        traces,
        max_steps=max_steps,
    )
    state = flow.start(TaskState("calculator_dev_task", INSTRUCTION, workspace, "sft"))
    while state.status is WorkflowStatus.WAITING_APPROVAL:
        approvals.decide(state.pending_approval_id, False, "development-evaluator")
        state = flow.resume(state)

    after_test = verify(workspace)
    after_source = (workspace / "calculator.py").read_text()
    rows = traces.read("calculator_dev_task")
    summary = {
        "instruction": INSTRUCTION,
        "terminal_status": state.status.value,
        "success": state.status is WorkflowStatus.SUCCEEDED and after_test["exit_code"] == 0,
        "steps": state.step,
        "final_message": state.final_message,
        "pre_test": before_test,
        "post_test": after_test,
        "plan_revisions": sum(row["event"] == "plan_revised" for row in rows),
        "file_change_attempts": sum(
            row["event"] == "file_operation" and row["payload"]["op"] in {"write", "replace"}
            for row in rows
        ),
        "file_changes": sum(
            row["event"] == "file_operation"
            and row["payload"]["op"] in {"write", "replace"}
            and not row["payload"]["outcome"].startswith("replacement already applied")
            for row in rows
        ),
        "commands_observed": [
            {
                "command": row["payload"]["command"],
                "purpose": row["payload"]["purpose"],
                "exit_code": row["payload"]["exit_code"],
            }
            for row in rows
            if row["event"] == "command_observed"
        ],
        "source_diff": "".join(
            difflib.unified_diff(
                before_source.splitlines(keepends=True),
                after_source.splitlines(keepends=True),
                fromfile="calculator.py.before",
                tofile="calculator.py.after",
            )
        ),
        "trace": str(traces.path_for("calculator_dev_task")),
        "scope": "LocalTestExecutor preflight on an allocated GPU node; not Docker evidence.",
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    outputs = getattr(client, "outputs", None)
    if outputs is not None:
        (output / "model_outputs.json").write_text(json.dumps(outputs, indent=2) + "\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--chat-template", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, default=Path("app/demo_fixture"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    torch.manual_seed(42)
    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    tokenizer.chat_template = args.chat_template.read_text()
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        revision=args.revision,
        quantization_config=quant,
        device_map="auto",
    )
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    client = TransformersClient(model, tokenizer)
    summary = run_task(args.output, client, args.fixture)
    print(json.dumps(summary, indent=2))
    if not summary["success"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
