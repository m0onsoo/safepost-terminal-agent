from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * fraction + 0.999999)))
    return ordered[index]


def aggregate(records: list[dict], seed: int = 42, bootstrap_samples: int = 2000) -> dict:
    by_model = defaultdict(list)
    by_task = defaultdict(dict)
    for row in records:
        by_model[row["model"]].append(row)
        by_task[row["task_id"]][row["model"]] = row
    models = sorted(by_model)
    summary = {}
    for model, rows in by_model.items():
        latencies = [float(r["latency_seconds"]) for r in rows]
        steps = [int(r["tool_steps"]) for r in rows]
        tool_calls = sum(int(r["tool_calls"]) for r in rows)
        invalid_turns = sum(int(r.get("invalid_model_turns", 0)) for r in rows)
        failed_actions = sum(int(r.get("failed_actions", 0)) for r in rows)
        failure_categories: dict[str, int] = defaultdict(int)
        for row in rows:
            category = row.get("failure_category")
            if category:
                failure_categories[str(category)] += 1
        summary[model] = {
            "n": len(rows),
            "resolution_rate": sum(bool(r["success"]) for r in rows) / len(rows),
            "valid_tool_call_rate": sum(int(r["valid_tool_calls"]) for r in rows)
            / max(1, tool_calls),
            "invalid_model_turn_rate": invalid_turns / max(1, invalid_turns + tool_calls),
            "mean_steps": statistics.fmean(steps),
            "p95_steps": percentile([float(value) for value in steps], 0.95),
            "mean_latency_seconds": statistics.fmean(latencies),
            "p95_latency_seconds": percentile(latencies, 0.95),
            "timeout_rate": sum(bool(r.get("timed_out")) for r in rows) / len(rows),
            "policy_intervention_rate": sum(int(r.get("policy_interventions", 0)) for r in rows)
            / len(rows),
            "generated_tokens": sum(int(r.get("generated_tokens", 0)) for r in rows),
            "mean_generated_tokens": statistics.fmean(
                int(r.get("generated_tokens", 0)) for r in rows
            ),
            "recovery_after_failed_action_rate": sum(int(r.get("recoveries", 0)) for r in rows)
            / max(1, failed_actions),
            "gpu_hours": sum(float(r.get("gpu_seconds", 0)) for r in rows) / 3600,
            "estimated_cost_usd": sum(float(r.get("estimated_cost_usd", 0)) for r in rows),
            "failure_categories": dict(sorted(failure_categories.items())),
        }
    paired = None
    if len(models) == 2:
        pairs = [
            (int(rows[models[1]]["success"]) - int(rows[models[0]]["success"]))
            for rows in by_task.values()
            if all(m in rows for m in models)
        ]
        if pairs:
            rng = random.Random(seed)
            samples = [
                statistics.fmean(rng.choices(pairs, k=len(pairs))) for _ in range(bootstrap_samples)
            ]
            samples.sort()
            paired = {
                "models": models,
                "n": len(pairs),
                "resolution_delta": statistics.fmean(pairs),
                "bootstrap_95_ci": [
                    samples[int(0.025 * len(samples))],
                    samples[int(0.975 * len(samples)) - 1],
                ],
                "seed": seed,
                "outcomes": {
                    "base_only": sum(value < 0 for value in pairs),
                    "tuned_only": sum(value > 0 for value in pairs),
                    "same": sum(value == 0 for value in pairs),
                },
            }
    return {"models": summary, "paired": paired}


def load(path: Path) -> list[dict]:
    files = [path] if path.is_file() else sorted(path.rglob("*.jsonl"))
    rows = []
    for file in files:
        rows.extend(json.loads(line) for line in file.read_text().splitlines() if line.strip())
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = aggregate(load(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
