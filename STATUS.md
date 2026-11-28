# Current Status

- Current milestone: **8 — frozen comparative evaluation** (`IN_PROGRESS`); milestones 0, 1, 5, and 6 are verified.
- Last verified action: completed 56-step Qwen3-4B QLoRA, parsed the final 504-tensor LoRA artifact, and froze base/SFT manifests before either paired run. Adapter SHA-256 is `84e111887733f1013c0146fcd5853405b47b46bffe9418e2a999499c228e1a31`.
- Active/completed job IDs: full SFT jobs `14963686`, `14963733`, `14963734`, and `14963735` completed their staged checkpoints 15/30/45/56. Frozen evaluation jobs were submitted from the owner shell: behavior base `14988503`, behavior SFT `14988522`, model attacks base `14988609`, and model attacks SFT `14988610`; all were `PENDING (Priority)` at the recorded check. Do not duplicate them.
- Next action: after all four evaluation jobs finish, validate raw outputs and logs, generate paired bootstrap aggregates and the measured SVG chart, package the adapter, and finalize deliverables. Do not edit evaluator, prompt, template, policy, task list, or adapter before those runs.
- Decisions: Qwen3-4B exact revision selected after a 2/3 vs 0/3 vs 0/3 strict-format pilot; full SFT is 56 optimizer steps with gradient accumulation 16 and safe stage boundaries. Solo assumption, `code/` scope, unchanged assignment originals, no paid APIs, and no Hub push remain in force.
- Known issues: the login node has no Docker daemon, Node, ffmpeg, browser binary, uv, or tmux. Compose v5.7 configuration validation passed, but Docker build/health/restart and browser/MP4 verification require a suitable runtime. GPU compute is available through SLURM A40 jobs.

## Resume instructions

1. Read `AGENTS.md`, `SPEC.md`, `PLAN.md`, this file, and `docs/RUBRIC_MATRIX.md`.
2. Confirm `artifacts/training/sft-full-staged/status.json` remains completed at step 56 and that the adapter hash matches the frozen manifests.
3. Check jobs `14988503`, `14988522`, `14988609`, and `14988610`; raw output paths under `artifacts/evaluation/` are overwrite-protected. Never resubmit while any job is active or its expected result exists.
4. Resume the first non-verified acceptance gate. Preserve raw artifacts, generated datasets, and assignment originals.

