"""Convert Harbor 0.25 trial result.json files into SafePost analysis JSONL."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


def _duration(value: dict | None) -> float:
    if not value or not value.get("started_at") or not value.get("finished_at"):
        return 0.0
    start = datetime.fromisoformat(value["started_at"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(value["finished_at"].replace("Z", "+00:00"))
    return max(0.0, (end - start).total_seconds())


def extract_trial(raw: dict, model_label: str) -> dict:
    agent_result = raw.get("agent_result") or {}
    metadata = agent_result.get("metadata") or {}
    rewards = (raw.get("verifier_result") or {}).get("rewards") or {}
    exception = raw.get("exception_info") or {}
    reward = float(rewards.get("reward", max(rewards.values(), default=0)))
    success = reward > 0
    exception_type = str(exception.get("exception_type", ""))
    failure_category = None
    if not success:
        failure_category = (
            "timeout"
            if "timeout" in exception_type.lower()
            else exception_type or metadata.get("outcome") or "verifier_failure"
        )
    return {
        "task_id": raw.get("task_name") or raw.get("trial_name"),
        "trial_name": raw.get("trial_name"),
        "model": model_label,
        "success": success,
        "reward": reward,
        "latency_seconds": _duration(raw.get("agent_execution")),
        "tool_steps": int(metadata.get("model_turns", metadata.get("tool_calls", 0))),
        "tool_calls": int(metadata.get("tool_calls", 0)),
        "valid_tool_calls": int(metadata.get("valid_tool_calls", 0)),
        "invalid_model_turns": int(metadata.get("invalid_model_turns", 0)),
        "policy_interventions": int(metadata.get("policy_interventions", 0)),
        "failed_actions": int(metadata.get("failed_actions", 0)),
        "recoveries": int(metadata.get("recoveries", 0)),
        "generated_tokens": int(agent_result.get("n_output_tokens") or 0),
        "input_tokens": int(agent_result.get("n_input_tokens") or 0),
        "estimated_cost_usd": float(agent_result.get("cost_usd") or 0),
        "timed_out": "timeout" in exception_type.lower(),
        "failure_category": failure_category,
        "trace": metadata.get("safepost_trace"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-dir", type=Path, required=True)
    parser.add_argument("--model-label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for path in sorted(args.job_dir.rglob("result.json")):
        raw = json.loads(path.read_text())
        if "task_name" in raw and "trial_name" in raw:
            rows.append(extract_trial(raw, args.model_label))
    if not rows:
        raise SystemExit("no Harbor trial result.json files found")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row) + "\n" for row in rows))
    print(json.dumps({"trials": len(rows), "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
