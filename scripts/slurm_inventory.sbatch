#!/usr/bin/env bash
#SBATCH --job-name=safepost-inventory
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a40:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:05:00
#SBATCH --output=runs/slurm-inventory-%j.out
#SBATCH --error=runs/slurm-inventory-%j.err
set -euo pipefail
printf 'host=%s\n' "$(hostname)"
nvidia-smi
python3 --version
printf 'cuda_visible_devices=%s\n' "${CUDA_VISIBLE_DEVICES:-unset}"
df -h . "${SLURM_TMPDIR:-/tmp}"

