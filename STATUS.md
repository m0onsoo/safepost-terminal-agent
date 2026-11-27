# Current Status

- Current milestone: **6 — full staged SFT** (`IN_PROGRESS`); milestones 0, 1, and 5 are verified.
- Last verified action: regenerated all 491 official successful SWE-Gym OpenHands trajectories with runtime-identical strict action parsing; produced a repository-disjoint 445/46 split; validated 7,127 retained actions and found zero configured Terminal-Bench identifiers.
- Active/completed job IDs: full SFT stage 1 job `14963686` is active and targets optimizer step 15/56. Model pilots `14963212`–`14963214`, final smoke `14963609`, resume `14963618`, and 8,192-token smoke `14963620` completed. The unscheduled monolithic duplicate `14963678` was canceled before allocation.
- Next action: when stage 1 completes, verify `checkpoint-15` and submit stages targeting 30, 45, and 56 with the same resolved configuration and scheduler. Then load the final adapter, run development and frozen comparative evaluations, and update deliverables.
- Decisions: Qwen3-4B exact revision selected after a 2/3 vs 0/3 vs 0/3 strict-format pilot; full SFT is 56 optimizer steps with gradient accumulation 16 and safe stage boundaries. Solo assumption, `code/` scope, unchanged assignment originals, no paid APIs, and no Hub push remain in force.
- Known issues: the login node has no Docker daemon, Node, ffmpeg, browser binary, uv, or tmux. Compose v5.7 configuration validation passed, but Docker build/health/restart and browser/MP4 verification require a suitable runtime. GPU compute is available through SLURM A40 jobs.

## Resume instructions

1. Read `AGENTS.md`, `SPEC.md`, `PLAN.md`, this file, and `docs/RUBRIC_MATRIX.md`.
2. Run `sacct -j 14963686` and inspect `runs/sft-stage-14963686.{out,err}` plus `artifacts/training/sft-full-staged/status.json`; never duplicate an active job.
3. After a successful stage, resume only from the highest valid `checkpoint-*` in `artifacts/training/sft-full-staged/`, preserving the 56-step config and targeting the next documented boundary.
4. Resume the first non-verified acceptance gate. Preserve raw artifacts, generated datasets, and assignment originals.

