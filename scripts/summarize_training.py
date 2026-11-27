"""Rebuild a compact training summary from immutable Trainer checkpoints and status."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def summarize(run_dir: Path, allocated_seconds: int = 0) -> dict[str, object]:
    checkpoints = sorted(
        (path for path in run_dir.glob("checkpoint-*") if path.is_dir()),
        key=lambda path: int(re.search(r"(\d+)$", path.name).group(1)),
    )
    if not checkpoints:
        raise ValueError("no trainer checkpoints found")
    state = json.loads((checkpoints[-1] / "trainer_state.json").read_text())
    history = state.get("log_history", [])
    train = [row for row in history if "loss" in row]
    evaluation = [row for row in history if "eval_loss" in row]
    adapter = run_dir / "final_adapter" / "adapter_model.safetensors"
    return {
        "state": json.loads((run_dir / "status.json").read_text())["state"],
        "global_step": state["global_step"],
        "latest_checkpoint": str(checkpoints[-1]),
        "train_loss_first": train[0]["loss"] if train else None,
        "train_loss_last": train[-1]["loss"] if train else None,
        "train_loss_min": min((row["loss"] for row in train), default=None),
        "evaluation": evaluation,
        "allocated_gpu_seconds": allocated_seconds,
        "allocated_gpu_hours": allocated_seconds / 3600,
        "adapter_model_sha256": (
            hashlib.sha256(adapter.read_bytes()).hexdigest() if adapter.is_file() else None
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--allocated-seconds", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.run_dir, args.allocated_seconds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
