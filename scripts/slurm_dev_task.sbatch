#!/usr/bin/env bash
#SBATCH --job-name=safepost-dev-task
#SBATCH --partition=debug
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=00:30:00
#SBATCH --output=runs/dev-task-%j.out
#SBATCH --error=runs/dev-task-%j.err
set -euo pipefail

if [ "$#" -ne 1 ]; then
  printf 'usage: sbatch %s OUTPUT_DIR\n' "$0" >&2
  exit 2
fi

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
.venv/bin/python -m evals.development.model_dev_task \
  --model Qwen/Qwen3-4B-Instruct-2507 \
  --revision cdbee75f17c01a7cc42f958dc650907174af0554 \
  --adapter artifacts/training/sft-full-staged/final_adapter \
  --chat-template training/templates/safepost_chat_template.jinja \
  --fixture app/demo_fixture \
  --output "$1"
