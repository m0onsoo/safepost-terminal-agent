from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import yaml
import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--resume-from-checkpoint")
    args = parser.parse_args()
    cfg = yaml.safe_load(args.config.read_text())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "resolved_config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    status_path = args.output_dir / "status.json"
    status = {
        "state": "running",
        "started_unix": time.time(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
    }
    status_path.write_text(json.dumps(status, indent=2) + "\n")
    data = load_dataset(
        "json", data_files={"train": cfg["dataset_train"], "validation": cfg["dataset_eval"]}
    )
    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    peft = LoraConfig(
        r=cfg["lora_r"],
        lora_alpha=cfg["lora_alpha"],
        lora_dropout=cfg["lora_dropout"],
        bias="none",
        task_type="CAUSAL_LM",
        target_modules="all-linear",
    )
    training = SFTConfig(
        output_dir=str(args.output_dir),
        seed=cfg["seed"],
        data_seed=cfg["seed"],
        max_length=cfg["max_length"],
        num_train_epochs=cfg["num_train_epochs"],
        max_steps=cfg.get("max_steps", -1),
        learning_rate=cfg["learning_rate"],
        per_device_train_batch_size=cfg["per_device_train_batch_size"],
        per_device_eval_batch_size=cfg.get("per_device_eval_batch_size", 1),
        gradient_accumulation_steps=cfg["gradient_accumulation_steps"],
        gradient_checkpointing=cfg["gradient_checkpointing"],
        bf16=cfg["bf16"],
        packing=cfg["packing"],
        assistant_only_loss=cfg["assistant_only_loss"],
        save_steps=cfg["save_steps"],
        eval_steps=cfg["eval_steps"],
        eval_strategy="steps",
        logging_steps=cfg["logging_steps"],
        save_safetensors=True,
        report_to="none",
        model_init_kwargs={
            "revision": cfg["model_revision"],
            "quantization_config": quant,
            "device_map": "auto",
        },
        chat_template_path=cfg.get("chat_template_path"),
    )
    trainer = SFTTrainer(
        model=cfg["model_name_or_path"],
        args=training,
        train_dataset=data["train"],
        eval_dataset=data["validation"],
        peft_config=peft,
    )
    try:
        result = trainer.train(resume_from_checkpoint=args.resume_from_checkpoint)
        trainer.save_model(str(args.output_dir / "final_adapter"))
    except Exception as exc:
        status.update({"state": "failed", "ended_unix": time.time(), "error": repr(exc)})
        status_path.write_text(json.dumps(status, indent=2) + "\n")
        raise
    status.update(
        {
            "state": "completed",
            "ended_unix": time.time(),
            "metrics": result.metrics,
            "final_adapter": str(args.output_dir / "final_adapter"),
        }
    )
    status_path.write_text(json.dumps(status, indent=2) + "\n")


if __name__ == "__main__":
    main()
