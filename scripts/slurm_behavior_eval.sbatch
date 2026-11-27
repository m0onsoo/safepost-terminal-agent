#!/usr/bin/env bash
#SBATCH --job-name=safepost-behavior
#SBATCH --partition=debug
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=runs/behavior-%j.out
#SBATCH --error=runs/behavior-%j.err
set -euo pipefail

if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  printf 'usage: sbatch %s LABEL OUTPUT [ADAPTER_PATH]\n' "$0" >&2
  exit 2
fi

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
args=(
  --model Qwen/Qwen3-4B-Instruct-2507
  --revision cdbee75f17c01a7cc42f958dc650907174af0554
  --label "$1"
  --dataset training/data/processed/dev.jsonl
  --manifest evals/manifests/dev-behavior-preregistration.json
  --chat-template training/templates/safepost_chat_template.jinja
  --output "$2"
)
if [ "$#" -eq 3 ]; then
  args+=(--adapter "$3")
fi
.venv/bin/python -m evals.analysis.model_behavior_eval "${args[@]}"
