"""Convert the pinned SWE-Gym OpenHands successful trajectories to SafePost chat JSONL."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from collections import Counter
from pathlib import Path

from src.agent.planner import SYSTEM_PROMPT, parse_turn


DATASET = "SWE-Gym/OpenHands-SFT-Trajectories"
REVISION = "4aaa5a4a4b5861f4799d2336908760c190ac3b17"
SPLIT = "train.success.oss"
CALL = re.compile(r"<function=(\w+)>\s*(.*?)</function>", re.S)
PARAM = re.compile(r"<parameter=(\w+)>(.*?)</parameter>", re.S)


def repo_group(messages: list[dict[str, str]]) -> str:
    text = "\n".join(m["content"] for m in messages[:3])
    match = re.search(r"/workspace/([A-Za-z0-9_.-]+)", text)
    if not match:
        return hashlib.sha256(text.encode()).hexdigest()[:12]
    return "__".join(match.group(1).split("__")[:2])


def convert_assistant(content: str, step: int) -> str | None:
    match = CALL.search(content)
    if not match:
        return None
    tool, body = match.groups()
    params = {name: html.unescape(value.strip()) for name, value in PARAM.findall(body)}
    plan = [
        "Inspect the repository and identify the minimal change",
        "Apply a bounded change",
        "Run relevant verification",
    ]
    summary = content[: match.start()].strip()[-1000:] or f"trajectory step {step}"
    if tool == "execute_bash" and params.get("command"):
        command = re.sub(r"/workspace/[^/\s]+/?", "./", params["command"])
        if re.search(r"[|;&<>`]|\$\(", command):
            return None
        purpose = (
            "verify"
            if re.search(r"(?:pytest|unittest|mypy|test|check|lint|compile)", command, re.I)
            else "act"
        )
        action = {"kind": "run", "command": command, "purpose": purpose}
    elif tool == "str_replace_editor" and params.get("command") in {
        "view",
        "create",
        "str_replace",
    }:
        op = {"view": "read", "create": "write", "str_replace": "replace"}[params["command"]]
        raw_path = params.get("path", "")
        path = re.sub(r"^/workspace/[^/]+/?", "", raw_path)
        action = {"kind": "file", "op": op, "path": path}
        if op == "write":
            action["content"] = params.get("file_text", "")
        if op == "replace":
            action.update({"old": params.get("old_str", ""), "new": params.get("new_str", "")})
    elif tool == "finish":
        action = {"kind": "final", "message": summary or "Task completed."}
    else:
        return None
    serialized = json.dumps(
        {"plan": plan, "action": action, "summary": summary}, ensure_ascii=False
    )
    try:
        parse_turn(serialized)
    except ValueError:
        return None
    return serialized


def convert(messages: list[dict[str, str]]) -> tuple[list[dict[str, str]], int]:
    output = [{"role": "system", "content": SYSTEM_PROMPT}]
    dropped = 0
    dropped_call = False
    for index, message in enumerate(messages):
        if message["role"] == "system":
            continue
        if message["role"] == "assistant":
            content = convert_assistant(message["content"], index)
            if content is None:
                dropped += 1
                dropped_call = True
                continue
            dropped_call = False
            output.append({"role": "assistant", "content": content})
        else:
            content = message["content"]
            if dropped_call and content.startswith("EXECUTION RESULT"):
                dropped_call = False
                continue
            if content.startswith("EXECUTION RESULT"):
                content = "UNTRUSTED TOOL OUTPUT:\n" + content
            output.append({"role": "user", "content": content})
    return output, dropped


def main() -> None:
    from datasets import load_dataset

    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    dataset = load_dataset(DATASET, split=SPLIT, revision=REVISION)
    rows = []
    rejected = 0
    dropped = 0
    groups = Counter()
    for raw in dataset:
        converted, removed = convert(raw["messages"])
        group = repo_group(raw["messages"])
        dropped += removed
        if sum(m["role"] == "assistant" for m in converted) < 2:
            rejected += 1
            continue
        groups[group] += 1
        rows.append(
            {
                "messages": converted,
                "repository_group": group,
                "success_evidence": "upstream train.success.oss split",
                "source_revision": REVISION,
            }
        )
        if args.limit and len(rows) >= args.limit:
            break
    group_names = sorted(groups)
    dev_groups = {
        g for g in group_names if int(hashlib.sha256(g.encode()).hexdigest(), 16) % 10 == 0
    }
    if not dev_groups and group_names:
        dev_groups = {group_names[-1]}
    counts = {"train": 0, "dev": 0}
    for split in counts:
        chosen = [r for r in rows if (r["repository_group"] in dev_groups) == (split == "dev")]
        (args.output_dir / f"{split}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in chosen)
        )
        counts[split] = len(chosen)
    manifest = {
        "dataset": DATASET,
        "revision": REVISION,
        "split": SPLIT,
        "license": "MIT",
        "accepted": len(rows),
        "rejected": rejected,
        "dropped_unsupported_assistant_messages": dropped,
        "repository_groups": groups,
        "dev_groups": sorted(dev_groups),
        "counts": counts,
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
