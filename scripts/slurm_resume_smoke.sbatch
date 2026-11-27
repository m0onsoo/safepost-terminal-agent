#!/usr/bin/env bash
#SBATCH --job-name=safepost-sft-resume
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=runs/sft-resume-%j.out
#SBATCH --error=runs/sft-resume-%j.err
set -euo pipefail

if [ "$#" -ne 1 ]; then
  printf 'usage: sbatch %s CHECKPOINT_PATH\n' "$0" >&2
  exit 2
fi

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
run_dir="artifacts/training/sft-resume-${SLURM_JOB_ID}"
mkdir -p "$run_dir"
.venv/bin/python -m training.scripts.train_sft \
  --config training/configs/sft-smoke.yaml \
  --output-dir "$run_dir" \
  --resume-from-checkpoint "$1"
.venv/bin/python -m training.scripts.verify_adapter \
  --base-model Qwen/Qwen3-4B-Instruct-2507 \
  --revision cdbee75f17c01a7cc42f958dc650907174af0554 \
  --adapter "$run_dir/final_adapter" \
  --dataset-example training/data/smoke/train.jsonl \
  --output "$run_dir/adapter_smoke.json"
