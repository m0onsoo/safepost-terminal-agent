#!/usr/bin/env bash
#SBATCH --job-name=safepost-seqlen
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=runs/sft-seqlen-%j.out
#SBATCH --error=runs/sft-seqlen-%j.err
set -euo pipefail

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
run_dir="artifacts/training/sft-seqlen-${SLURM_JOB_ID}"
mkdir -p "$run_dir"
.venv/bin/python -m training.scripts.train_sft \
  --config training/configs/sft-seqlen-smoke.yaml \
  --output-dir "$run_dir"
