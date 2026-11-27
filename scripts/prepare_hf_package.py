"""Create an upload-ready, local-only Hugging Face PEFT adapter package."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
BASE_REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
DATA_REVISION = "4aaa5a4a4b5861f4799d2336908760c190ac3b17"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--training-config", type=Path, required=True)
    parser.add_argument("--evaluation-summary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    required = [args.adapter / "adapter_model.safetensors", args.adapter / "adapter_config.json"]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit(f"missing adapter files: {missing}")
    if args.output.exists():
        raise SystemExit("output already exists; package generation never overwrites evidence")
    args.output.mkdir(parents=True)
    shutil.copytree(args.adapter, args.output / "adapter")
    shutil.copy2(args.training_config, args.output / "training_config.json")
    evaluation = None
    if args.evaluation_summary:
        evaluation = json.loads(args.evaluation_summary.read_text())
        shutil.copy2(args.evaluation_summary, args.output / "evaluation_summary.json")

    card = f"""---
base_model: {BASE_MODEL}
library_name: peft
license: apache-2.0
datasets:
- SWE-Gym/OpenHands-SFT-Trajectories
tags:
- terminal-agent
- qlora
- safepost
---

# SafePost Qwen3-4B SFT adapter

This is the PEFT adapter produced for USC CSCI 599 Assignment 4. It targets
`{BASE_MODEL}` at immutable revision `{BASE_REVISION}` and is distributed under
Apache-2.0, matching the base model. Training used only officially released successful
SWE-Gym/OpenHands trajectories at revision `{DATA_REVISION}`; Terminal-Bench was excluded
from training and used only as a planned evaluation target.

## Intended use

Load this adapter locally with PEFT or vLLM for the SafePost terminal-agent harness. It is
not a general security boundary: the repository's code-enforced policy, sandbox, approval
service, and verification loop remain mandatory.

## Training

QLoRA SFT used deterministic seed 42, NF4 double quantization, BF16 compute, response-only
loss, 8,192-token sequences, LoRA rank 16 and a repository-disjoint 445/46 train/dev split.
The complete resolved configuration is included as `training_config.json`.

## Evaluation and limitations

Measured results, including negative or blocked results, are included in
`evaluation_summary.json` when available. Lexical contamination checks do not prove semantic
or pretraining decontamination. The model can emit invalid, unsafe, or incorrect actions and
must never receive host credentials or an unrestricted shell.

No Hub publication was performed by this packaging command.
"""
    (args.output / "README.md").write_text(card)
    provenance = {
        "base_model": BASE_MODEL,
        "base_revision": BASE_REVISION,
        "dataset_revision": DATA_REVISION,
        "adapter_model_sha256": sha256(required[0]),
        "training_config_sha256": sha256(args.output / "training_config.json"),
        "evaluation_included": evaluation is not None,
        "publication_performed": False,
    }
    (args.output / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    (args.output / "UPLOAD_COMMAND.md").write_text(
        "# Optional publication\n\n"
        "After owner review, set `ENABLE_HF_PUSH=1` and `HF_TOKEN`, then run:\n\n"
        "```bash\n"
        "huggingface-cli upload OWNER/REPOSITORY artifacts/hf-package\n"
        "```\n\nThis command was prepared but not executed.\n"
    )
    print(json.dumps(provenance, indent=2))


if __name__ == "__main__":
    main()
