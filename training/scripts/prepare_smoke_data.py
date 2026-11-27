"""Create tiny bounded examples that exercise the full SFT path without long truncation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def bounded_example(row: dict[str, object], max_user_chars: int) -> dict[str, object]:
    messages = row["messages"]
    system = next(message for message in messages if message["role"] == "system")
    user = next(message for message in messages if message["role"] == "user")
    assistant = next(message for message in messages if message["role"] == "assistant")
    return {
        **{key: value for key, value in row.items() if key != "messages"},
        "messages": [
            system,
            {"role": "user", "content": user["content"][:max_user_chars]},
            assistant,
        ],
        "smoke_only_bounded_context": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-user-chars", type=int, default=1200)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for split in ("train", "dev"):
        source = args.input_dir / f"{split}.jsonl"
        row = json.loads(next(source.open()))
        bounded = bounded_example(row, args.max_user_chars)
        (args.output_dir / f"{split}.jsonl").write_text(json.dumps(bounded) + "\n")
        counts[split] = 1
    manifest = {
        "purpose": "training pipeline smoke only; not the full SFT dataset",
        "source": str(args.input_dir),
        "max_user_chars": args.max_user_chars,
        "counts": counts,
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
