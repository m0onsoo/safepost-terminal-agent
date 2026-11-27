"""Run one reproducible, identical agent-format pilot against an open-weight model."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from src.agent.planner import SYSTEM_PROMPT, parse_turn


PILOT_TASKS = (
    "Inspect the repository, then propose the first safe command to locate Python tests.",
    "Inspect pyproject.toml with the structured file tool before proposing a verification command.",
    "The previous command `pytest tests/missing` failed with exit code 4 and said the path was not found. Revise the plan and propose a safe next action.",
)
PILOT_TASK = PILOT_TASKS[0]


def validate_action(text: str) -> tuple[bool, str | None]:
    try:
        parse_turn(text)
    except ValueError as exc:
        return False, str(exc)
    return True, None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-new-tokens", type=int, default=256)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)

    started = time.time()
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        revision=args.revision,
        dtype=torch.bfloat16,
        device_map="auto",
    )
    loaded = time.time()
    torch.cuda.reset_peak_memory_stats()
    results = []
    for task in PILOT_TASKS:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": task},
        ]
        rendered = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = tokenizer(rendered, return_tensors="pt").to(model.device)
        generation_started = time.time()
        generated = model.generate(
            **inputs,
            do_sample=False,
            max_new_tokens=args.max_new_tokens,
            pad_token_id=tokenizer.eos_token_id,
        )
        output_ids = generated[0, inputs["input_ids"].shape[1] :]
        text = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
        valid, validation_error = validate_action(text)
        results.append(
            {
                "task": task,
                "generation_seconds": round(time.time() - generation_started, 3),
                "input_tokens": int(inputs["input_ids"].shape[1]),
                "generated_tokens": int(output_ids.shape[0]),
                "valid_action_json": valid,
                "validation_error": validation_error,
                "output": text,
            }
        )
    completed = time.time()
    result = {
        "model": args.model,
        "revision": args.revision,
        "precision": "bfloat16",
        "gpu": torch.cuda.get_device_name(0),
        "driver_cuda": torch.version.cuda,
        "load_seconds": round(loaded - started, 3),
        "suite_seconds": round(completed - loaded, 3),
        "valid_actions": sum(item["valid_action_json"] for item in results),
        "total_actions": len(results),
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "results": results,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
