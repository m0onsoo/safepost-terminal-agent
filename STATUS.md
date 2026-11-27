# Current Status

- Current milestone: **6 — SFT smoke test** (`IN_PROGRESS`); milestones 0, 1, and 5 are verified.
- Last verified action: converted all 491 official successful SWE-Gym OpenHands trajectories at revision `4aaa5a4a4b5861f4799d2336908760c190ac3b17`; produced a repository-disjoint 445/46 split; validated 8,138 assistant JSON actions and found zero configured Terminal-Bench identifiers.
- Active/completed job IDs: inventory `14963112` completed (A40); duplicate pilot `14963153` canceled while pending; Qwen3-4B pilot `14963156` active on A40 at this snapshot.
- Next action: inspect pilot output, run the other two identical candidate pilots, record the model decision, then submit the two-step QLoRA smoke job and verify adapter reload/generation.
- Decisions: solo assumption; all authored work stays under `code/`; original uploaded files remain untouched; TRL+PEFT and Harbor pins accepted; no paid APIs or Hub push because controlling variables are unset.
- Known issues: the login node has no Docker daemon, Node, ffmpeg, browser binary, uv, or tmux. Compose v5.7 configuration validation passed, but Docker build/health/restart and browser/MP4 verification require a suitable runtime. GPU compute is available through SLURM A40 jobs.

## Resume instructions

1. Read `AGENTS.md`, `SPEC.md`, `PLAN.md`, this file, and `docs/RUBRIC_MATRIX.md`.
2. Run `sacct -j 14963156` and inspect `runs/model-pilot-14963156.{out,err}` plus `artifacts/model-pilots/qwen3-4b-debug.json`; never duplicate an active job.
3. For training, inspect each `artifacts/training/*/status.json` and latest checkpoint before resuming.
4. Resume the first non-verified acceptance gate. Preserve raw artifacts, generated datasets, and assignment originals.

