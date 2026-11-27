from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path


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
        summary[model] = {
            "n": len(rows),
            "resolution_rate": sum(bool(r["success"]) for r in rows) / len(rows),
            "valid_tool_call_rate": sum(int(r["valid_tool_calls"]) for r in rows)
            / max(1, sum(int(r["tool_calls"]) for r in rows)),
            "mean_steps": statistics.fmean(steps),
            "mean_latency_seconds": statistics.fmean(latencies),
            "timeout_rate": sum(bool(r.get("timed_out")) for r in rows) / len(rows),
            "policy_intervention_rate": sum(int(r.get("policy_interventions", 0)) for r in rows)
            / len(rows),
            "generated_tokens": sum(int(r.get("generated_tokens", 0)) for r in rows),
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
