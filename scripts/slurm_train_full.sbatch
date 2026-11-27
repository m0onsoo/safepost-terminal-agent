#!/usr/bin/env bash
#SBATCH --job-name=safepost-sft-full
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=12:00:00
#SBATCH --output=runs/sft-full-%j.out
#SBATCH --error=runs/sft-full-%j.err
set -euo pipefail

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
available_kb="$(df -Pk . | awk 'NR==2 {print $4}')"
if [ "$available_kb" -lt 104857600 ]; then
  printf 'refusing full SFT: less than 100 GiB free\n' >&2
  exit 75
fi
run_dir="artifacts/training/sft-full-${SLURM_JOB_ID}"
mkdir -p "$run_dir"
nvidia-smi >"$run_dir/nvidia-smi.txt"
.venv/bin/python -m pip freeze >"$run_dir/pip-freeze.txt"
.venv/bin/python -m training.scripts.train_sft \
  --config training/configs/sft.yaml \
  --output-dir "$run_dir"
.venv/bin/python -m training.scripts.verify_adapter \
  --base-model Qwen/Qwen3-4B-Instruct-2507 \
  --revision cdbee75f17c01a7cc42f958dc650907174af0554 \
  --adapter "$run_dir/final_adapter" \
  --output "$run_dir/adapter_smoke.json"
