#!/usr/bin/env bash
#SBATCH --job-name=safepost-sft-smoke
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=runs/sft-smoke-%j.out
#SBATCH --error=runs/sft-smoke-%j.err
set -euo pipefail

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
run_dir="artifacts/training/sft-smoke-${SLURM_JOB_ID}"
mkdir -p "$run_dir"
.venv/bin/python -m training.scripts.train_sft \
  --config training/configs/sft-smoke.yaml \
  --output-dir "$run_dir"
