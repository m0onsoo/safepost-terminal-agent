# Environment Inventory — 2026-11-26 America/Los_Angeles

## Assignment inputs (read-only)

- `../Assignment_4_Description.pdf`: 13 pages; SHA-256 `193df9fd4ce3f9132c7169af63f93d978237d52f09c8d3e457bd976254612108`.
- `../Capability-to-Code-Map.md`: SHA-256 `72c8c4cf02fb1e3991ca5e5637b7e7325e00e8611319a863284e9b52e5f31d17`.
- No additional rubric, syllabus, setup, submission, or `AGENTS.md` files were found at project start.

## Compute and storage

- Host: USC HPC login node `a01-04.hpc.usc.edu`, Rocky/RHEL-compatible Linux 4.18.
- CPU: 2 × AMD EPYC 7513, 64 physical cores visible.
- RAM: 251 GiB total, 197 GiB available; no swap.
- Project filesystem: 222 TiB total, 88 TiB available at observation.
- `/tmp`: 126 GiB total, 102 GiB available.
- Login-node GPU: no `nvidia-smi` command is exposed, as expected on this cluster.
- Allocated GPU evidence: SLURM job `14963112` completed on `b11-09` with one NVIDIA A40,
  46,068 MiB VRAM, driver 580.159.04 and reported CUDA 13.0. The shared Python stack has
  PyTorch 2.10.0+cu128; CUDA use is verified only inside allocated jobs. Raw output is
  `runs/slurm-inventory-14963112.out` (ignored from Git, retained locally).

## Tools

| Tool | Observed |
|---|---|
| Python | 3.11.9 |
| pip | 25.3 in project `.venv` (downgraded from 26.0.1 for pip-tools compatibility) |
| Git | 2.43.7 |
| Docker / Compose | no Docker daemon or CLI; standalone Compose v5.7.0 validator available in `/tmp`; an in-allocation A40-node probe also found no Docker socket, Docker/Podman/Nerdctl/Apptainer/Singularity/Buildah/rootless helper |
| uv | unavailable |
| Node / npm | unavailable |
| ffmpeg | unavailable on login and allocated A40 node |
| Chromium/Chrome/Playwright | browser binaries unavailable on login and allocated A40 node |
| tmux | unavailable |
| SLURM | available; A40 allocation verified |
| Training stack | transformers 5.22.0, datasets 5.0.1, PEFT 0.21.3, TRL 1.17.0, bitsandbytes 0.49.1, accelerate 1.15.0; `pip check` passed |
| PDF utilities | unavailable; pypdf 6.4.0 installed only under `/tmp/safepost-pdf` for read-only extraction |

Credential presence was checked without values: `HF_TOKEN`, `ENABLE_HF_PUSH`, `ALLOW_PAID_APIS`, `MAX_PAID_API_USD`, and `OPENAI_API_KEY` were all unset. The project-local Hugging Face cache was initially empty and now contains only downloaded public models/datasets used by the recorded jobs. This is a point-in-time observation, not a guarantee about other nodes.

