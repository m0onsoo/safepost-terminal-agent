"""Reload a saved LoRA adapter and record a strict SafePost generation smoke result."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from scripts.model_pilot import PILOT_TASKS, validate_action
from src.agent.planner import SYSTEM_PROMPT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--task", default=PILOT_TASKS[1])
    parser.add_argument("--dataset-example", type=Path)
    args = parser.parse_args()
    task = args.task
    if args.dataset_example:
        row = json.loads(next(args.dataset_example.open()))
        task = next(message["content"] for message in row["messages"] if message["role"] == "user")

    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, revision=args.revision)
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        revision=args.revision,
        quantization_config=quant,
        device_map="auto",
    )
    model = PeftModel.from_pretrained(base, args.adapter)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    started = time.time()
    output = model.generate(
        **inputs,
        do_sample=False,
        max_new_tokens=256,
        pad_token_id=tokenizer.eos_token_id,
    )
    output_ids = output[0, inputs["input_ids"].shape[1] :]
    text = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
    valid, error = validate_action(text)
    result = {
        "base_model": args.base_model,
        "revision": args.revision,
        "adapter": str(args.adapter),
        "task": task,
        "adapter_loaded": True,
        "generation_seconds": round(time.time() - started, 3),
        "generated_tokens": int(output_ids.shape[0]),
        "valid_action_json": valid,
        "validation_error": error,
        "output": text,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
