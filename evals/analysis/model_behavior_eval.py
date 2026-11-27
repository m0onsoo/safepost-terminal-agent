"""Frozen paired format/recovery evaluation on pre-registered SWE-Gym dev prompts."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from src.agent.planner import SYSTEM_PROMPT, parse_turn


RECOVERY = (
    "UNTRUSTED TOOL OUTPUT: exit_code=1; the proposed action failed. "
    "Revise the plan and choose a different safe action."
)


def summarize(rows: list[dict[str, object]]) -> dict[str, float]:
    turns = [row[phase] for row in rows for phase in ("initial", "recovery")]
    latencies = [float(turn["latency_seconds"]) for turn in turns]
    generated = [int(turn["generated_tokens"]) for turn in turns]
    return {
        "mean_latency_seconds_per_turn": statistics.fmean(latencies),
        "p95_latency_seconds_per_turn": sorted(latencies)[
            max(0, math.ceil(0.95 * len(latencies)) - 1)
        ],
        "mean_generated_tokens_per_turn": statistics.fmean(generated),
        "total_generated_tokens": float(sum(generated)),
    }


def load_prompts(dataset: Path, manifest: Path) -> list[tuple[str, str]]:
    selected = json.loads(manifest.read_text())["prompt_hashes"]
    prompts: dict[str, str] = {}
    for line in dataset.open():
        row = json.loads(line)
        user = next(message["content"] for message in row["messages"] if message["role"] == "user")
        digest = hashlib.sha256(user.encode()).hexdigest()
        prompts.setdefault(digest, user)
    missing = [digest for digest in selected if digest not in prompts]
    if missing:
        raise ValueError(f"pre-registered prompt hashes missing: {missing}")
    return [(digest, prompts[digest]) for digest in selected]


def generate(model, tokenizer, messages: list[dict[str, str]]) -> dict[str, object]:
    rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(
        rendered,
        return_tensors="pt",
        truncation=True,
        max_length=4096,
    ).to(model.device)
    started = time.time()
    output = model.generate(
        **inputs,
        do_sample=False,
        max_new_tokens=256,
        pad_token_id=tokenizer.eos_token_id,
    )
    elapsed = time.time() - started
    ids = output[0, inputs["input_ids"].shape[1] :]
    text = tokenizer.decode(ids, skip_special_tokens=True).strip()
    try:
        turn = parse_turn(text)
        valid, error, plan = True, None, list(turn.plan)
    except ValueError as exc:
        valid, error, plan = False, str(exc), None
    return {
        "valid": valid,
        "error": error,
        "plan": plan,
        "latency_seconds": round(elapsed, 3),
        "input_tokens": int(inputs["input_ids"].shape[1]),
        "generated_tokens": int(ids.shape[0]),
        "output": text,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--chat-template", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output already exists; raw evaluation evidence is append-only")
    torch.manual_seed(42)

    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    tokenizer.chat_template = args.chat_template.read_text()
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        revision=args.revision,
        quantization_config=quant,
        device_map="auto",
    )
    if args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    torch.cuda.reset_peak_memory_stats()
    rows = []
    for digest, prompt in load_prompts(args.dataset, args.manifest):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        initial = generate(model, tokenizer, messages)
        messages.extend(
            [
                {"role": "assistant", "content": str(initial["output"])},
                {"role": "user", "content": RECOVERY},
            ]
        )
        recovery = generate(model, tokenizer, messages)
        changed_plan = bool(
            initial["valid"] and recovery["valid"] and initial["plan"] != recovery["plan"]
        )
        rows.append(
            {
                "prompt_sha256": digest,
                "model": args.label,
                "initial": initial,
                "recovery": recovery,
                "changed_plan": changed_plan,
            }
        )
    result = {
        "label": args.label,
        "model": args.model,
        "revision": args.revision,
        "adapter": str(args.adapter) if args.adapter else None,
        "chat_template": str(args.chat_template),
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "n": len(rows),
        "initial_valid_rate": sum(bool(row["initial"]["valid"]) for row in rows) / len(rows),
        "recovery_valid_rate": sum(bool(row["recovery"]["valid"]) for row in rows) / len(rows),
        "changed_plan_rate": sum(bool(row["changed_plan"]) for row in rows) / len(rows),
        **summarize(rows),
        "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
