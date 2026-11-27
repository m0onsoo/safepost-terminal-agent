"""Aggregate paired base/SFT behavior-format runs with deterministic bootstrap intervals."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


BOOLEAN_METRICS = {
    "initial_valid": lambda row: bool(row["initial"]["valid"]),
    "recovery_valid": lambda row: bool(row["recovery"]["valid"]),
    "changed_plan": lambda row: bool(row["changed_plan"]),
}


def paired_interval(differences: list[int], samples: int = 10_000) -> list[float]:
    rng = random.Random(42)
    n = len(differences)
    draws = sorted(
        sum(differences[rng.randrange(n)] for _ in range(n)) / n for _ in range(samples)
    )
    return [draws[int(0.025 * samples)], draws[int(0.975 * samples) - 1]]


def compare(base: dict, sft: dict) -> dict[str, object]:
    base_rows = {row["prompt_sha256"]: row for row in base["rows"]}
    sft_rows = {row["prompt_sha256"]: row for row in sft["rows"]}
    if set(base_rows) != set(sft_rows):
        raise ValueError("paired runs do not contain identical prompt hashes")
    ordered = sorted(base_rows)
    metrics = {}
    for name, getter in BOOLEAN_METRICS.items():
        pairs = [(getter(base_rows[key]), getter(sft_rows[key])) for key in ordered]
        differences = [int(tuned) - int(original) for original, tuned in pairs]
        metrics[name] = {
            "base_rate": sum(original for original, _ in pairs) / len(pairs),
            "sft_rate": sum(tuned for _, tuned in pairs) / len(pairs),
            "delta": sum(differences) / len(differences),
            "paired_bootstrap_95_ci": paired_interval(differences),
            "outcomes": {
                "improved": sum(not original and tuned for original, tuned in pairs),
                "regressed": sum(original and not tuned for original, tuned in pairs),
                "both": sum(original and tuned for original, tuned in pairs),
                "neither": sum(not original and not tuned for original, tuned in pairs),
            },
        }
    return {
        "n": len(ordered),
        "base_label": base["label"],
        "sft_label": sft["label"],
        "metrics": metrics,
        "efficiency": {
            "base_total_generated_tokens": base["total_generated_tokens"],
            "sft_total_generated_tokens": sft["total_generated_tokens"],
            "base_mean_latency_seconds_per_turn": base["mean_latency_seconds_per_turn"],
            "sft_mean_latency_seconds_per_turn": sft["mean_latency_seconds_per_turn"],
            "base_peak_vram_bytes": base["peak_vram_bytes"],
            "sft_peak_vram_bytes": sft["peak_vram_bytes"],
        },
        "scope": "Held-out behavior-format/recovery evaluation; not task resolution.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--sft", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(json.loads(args.base.read_text()), json.loads(args.sft.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
