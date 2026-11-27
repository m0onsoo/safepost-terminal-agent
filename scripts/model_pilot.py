"""Run one reproducible, identical agent-format pilot against an open-weight model."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from src.agent.planner import SYSTEM_PROMPT, parse_turn


PILOT_TASK = "Inspect the repository, then propose the first safe command to locate Python tests."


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
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": PILOT_TASK},
    ]
    rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(rendered, return_tensors="pt").to(model.device)
    torch.cuda.reset_peak_memory_stats()
    generated = model.generate(
        **inputs,
        do_sample=False,
        max_new_tokens=args.max_new_tokens,
        pad_token_id=tokenizer.eos_token_id,
    )
    completed = time.time()
    output_ids = generated[0, inputs["input_ids"].shape[1] :]
    text = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
    valid, validation_error = validate_action(text)
    result = {
        "model": args.model,
        "revision": args.revision,
        "task": PILOT_TASK,
        "precision": "bfloat16",
        "gpu": torch.cuda.get_device_name(0),
        "driver_cuda": torch.version.cuda,
        "load_seconds": round(loaded - started, 3),
        "generation_seconds": round(completed - loaded, 3),
        "input_tokens": int(inputs["input_ids"].shape[1]),
        "generated_tokens": int(output_ids.shape[0]),
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "valid_action_json": valid,
        "validation_error": validation_error,
        "output": text,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
