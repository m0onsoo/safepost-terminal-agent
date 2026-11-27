#!/usr/bin/env bash
#SBATCH --job-name=safepost-pilot
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=runs/model-pilot-%j.out
#SBATCH --error=runs/model-pilot-%j.err
set -euo pipefail

if [ "$#" -ne 3 ]; then
  printf 'usage: sbatch %s MODEL REVISION OUTPUT_JSON\n' "$0" >&2
  exit 2
fi

export HF_HOME="${PWD}/artifacts/hf-cache"
export TOKENIZERS_PARALLELISM=false
mkdir -p "$(dirname "$3")"
.venv/bin/python -m scripts.model_pilot \
  --model "$1" \
  --revision "$2" \
  --output "$3"
