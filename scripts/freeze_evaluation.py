"""Freeze immutable comparative-evaluation manifests after the final adapter exists."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from src.agent.planner import SYSTEM_PROMPT, parse_turn


ROOT = Path(__file__).resolve().parents[1]


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest_file(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", type=Path, required=True)
    args = parser.parse_args()
    adapter_file = args.adapter / "adapter_model.safetensors"
    if not adapter_file.is_file():
        raise SystemExit(f"missing final adapter: {adapter_file}")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("tracked worktree must be clean before freezing evaluation")

    revision = git("rev-parse", "HEAD")
    frozen_at = datetime.now(timezone.utc).isoformat()
    template = json.loads((ROOT / "evals/manifests/frozen-eval.template.json").read_text())
    subset = json.loads((ROOT / "evals/manifests/subset-preregistration.json").read_text())
    template.update(
        {
            "status": "FROZEN_BEFORE_PAIRED_RUNS",
            "frozen_at": frozen_at,
            "agent_revision": revision,
            "system_prompt_sha256": digest_bytes(SYSTEM_PROMPT.encode()),
            "tool_schema_sha256": digest_bytes(inspect.getsource(parse_turn).encode()),
            "policy_source_sha256": digest_file(ROOT / "src/security/policy.py"),
            "agent_source_sha256": digest_file(ROOT / "src/agent/workflow.py"),
            "chat_template_sha256": digest_file(
                ROOT / "training/templates/safepost_chat_template.jinja"
            ),
            "adapter_model_sha256": digest_file(adapter_file),
            "task_ids": subset["task_ids"],
            "sampling_method": subset["sampling_method"],
        }
    )
    template["models"][1]["revision"] = digest_file(adapter_file)
    (ROOT / "evals/manifests/frozen-eval.json").write_text(
        json.dumps(template, indent=2) + "\n"
    )

    behavior_path = ROOT / "evals/manifests/dev-behavior-preregistration.json"
    behavior = json.loads(behavior_path.read_text())
    behavior.update(
        {
            "status": "FROZEN_BEFORE_BASE_OR_SFT_RUN",
            "frozen_at": frozen_at,
            "agent_revision": revision,
            "evaluator_source_sha256": digest_file(
                ROOT / "evals/analysis/model_behavior_eval.py"
            ),
            "system_prompt_sha256": digest_bytes(SYSTEM_PROMPT.encode()),
            "chat_template_sha256": digest_file(
                ROOT / "training/templates/safepost_chat_template.jinja"
            ),
            "adapter_model_sha256": digest_file(adapter_file),
        }
    )
    behavior_path.write_text(json.dumps(behavior, indent=2) + "\n")
    print(f"frozen manifests at revision {revision}")


if __name__ == "__main__":
    main()
