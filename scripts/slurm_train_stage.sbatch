#!/usr/bin/env bash
#SBATCH --job-name=safepost-sft-stage
#SBATCH --partition=debug
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=runs/sft-stage-%j.out
#SBATCH --error=runs/sft-stage-%j.err
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  printf 'usage: sbatch %s STOP_AFTER_STEP [CHECKPOINT_PATH]\n' "$0" >&2
  exit 2
fi

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
run_dir="artifacts/training/sft-full-staged"
mkdir -p "$run_dir"
nvidia-smi >"$run_dir/nvidia-smi-stage-${SLURM_JOB_ID}.txt"
if [ "$#" -eq 2 ]; then
  .venv/bin/python -m training.scripts.train_sft \
    --config training/configs/sft.yaml \
    --output-dir "$run_dir" \
    --resume-from-checkpoint "$2" \
    --stop-after-step "$1"
else
  .venv/bin/python -m training.scripts.train_sft \
    --config training/configs/sft.yaml \
    --output-dir "$run_dir" \
    --stop-after-step "$1"
fi
