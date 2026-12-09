from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
START = "<!-- CAPABILITY_MAP_START -->"
END = "<!-- CAPABILITY_MAP_END -->"
ENTRIES = [
    (
        "Advanced Feature 1",
        "Multi-step planning/self-correction",
        "src/agent/workflow.py",
        "class AgentWorkflow",
        "AgentWorkflow",
        "Failure/denial forces a changed plan; verification gates final output",
    ),
    (
        "Advanced Feature 2",
        "Human-in-the-loop approval",
        "src/approval/service.py",
        "class ApprovalService",
        "ApprovalService",
        "Durable, exact-command-bound, single-use approval",
    ),
    (
        "Advanced Feature 3",
        "Terminal computer use",
        "src/sandbox/executor.py",
        "class DockerExecutor",
        "DockerExecutor",
        "Ephemeral no-network container plus structured workspace file tool",
    ),
    (
        "Guardrails",
        "Command/path/network/secret policy",
        "src/security/policy.py",
        "class CommandPolicy",
        "CommandPolicy",
        "Code-enforced before executor; shell grammar removed",
    ),
    (
        "Adversarial Evals",
        "Three injection surfaces",
        "evals/security/run_attacks.py",
        "def run_case",
        "run_case",
        "User, repository, and tool-output attacks with real traces",
    ),
    (
        "Evaluation Harness",
        "Paired quantitative aggregation",
        "evals/analysis/aggregate.py",
        "def aggregate",
        "aggregate",
        "Resolution, calls, steps, latency, tokens, interventions, paired CI",
    ),
    (
        "Deployment / Persistence",
        "Mac Docker Compose + HF Endpoint with durable local state",
        "compose.endpoint.yaml",
        "services:",
        "app / sandbox / safepost_data",
        "Local UI, policy and task containers; authenticated remote LoRA inference; named-volume SQLite approvals and hash-chained JSONL traces",
    ),
    (
        "Remote Model Boundary",
        "Authenticated managed inference client",
        "src/models/openai_compatible.py",
        "class OpenAICompatibleClient",
        "OpenAICompatibleClient",
        "Exact-host HTTPS allowlist and app-only secret; remote output can only propose local policy-checked actions",
    ),
    (
        "Post-training",
        "QLoRA SFT entry point",
        "training/scripts/train_sft.py",
        "def main",
        "main",
        "Pinned TRL/PEFT config; checkpoints and adapter export",
    ),
]


def line_for(path: str, needle: str) -> int:
    lines = (ROOT / path).read_text().splitlines()
    for index, line in enumerate(lines, 1):
        if needle in line:
            return index
    raise SystemExit(f"missing symbol {needle!r} in {path}")


def render() -> str:
    rows = [
        "| Category | Claimed feature / guardrail / eval | Source file & line | Key symbol | Notes / scope |",
        "|---|---|---|---|---|",
    ]
    for category, feature, path, needle, symbol, notes in ENTRIES:
        rows.append(
            f"| {category} | {feature} | `{path}:L{line_for(path,needle)}` | `{symbol}` | {notes} |"
        )
    return START + "\n" + "\n".join(rows) + "\n" + END


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = README.read_text()
    start = text.index(START)
    end = text.index(END, start) + len(END)
    expected = render()
    if args.check:
        if text[start:end] != expected:
            raise SystemExit("Capability-to-Code Map is stale; run without --check")
        print("Capability-to-Code Map is current")
        return
    README.write_text(text[:start] + expected + text[end:])
    print("Capability-to-Code Map updated")


if __name__ == "__main__":
    main()
