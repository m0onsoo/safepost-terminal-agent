# Current Status

- Current milestone: **11 — assignment deliverables** (`IN_PROGRESS`); milestones 0, 1, 5, 6, 8, and 9 are verified within their explicitly reported scope.
- Last verified action: validated all four frozen base/SFT evaluation artifacts, reproduced the paired bootstrap aggregate and SVG, and checked all six model-driven attack trace hash chains. The 20-prompt behavior comparison improved strict initial and recovery validity from 5% to 100% (delta +95 percentage points; paired bootstrap 95% CI +85 to +100), while changed-plan remained 0% for both models.
- Active/completed job IDs: full SFT jobs `14963686`, `14963733`, `14963734`, and `14963735` completed checkpoints 15/30/45/56. Behavior base `14988503`, behavior SFT `14988522`, attack base `14988609`, and attack SFT `14988610` produced complete outputs with no exception/OOM/cancellation text. No known long-running job remains active or unaccounted for.
- Next action: after the owner sets `ENABLE_HF_PUSH`, `ALLOW_PAID_APIS`, `MAX_PAID_API_USD` and `HF_TOKEN`, publish the verified adapter, deploy the pinned authenticated endpoint, then run `compose.endpoint.yaml` and record the Mac demo. Do not change the frozen behavior result.
- Decisions: Qwen3-4B exact revision selected after a 2/3 vs 0/3 vs 0/3 strict-format pilot; full SFT is 56 optimizer steps with gradient accumulation 16 and safe stage boundaries. The Mac demo statically selects one authenticated managed endpoint while all effectful controls remain local. Solo assumption, `code/` scope and unchanged assignment originals remain in force; paid APIs and Hub push are still disabled because their required environment gates are unset.
- Known issues: the login node has no Docker daemon, Node, ffmpeg, browser binary, uv, or tmux. Compose v5.7 configuration validation passed, but Docker build/health/restart, Harbor task resolution, live-browser approval evidence, PDF rendering, and browser/MP4 verification require a suitable runtime. Model-driven attacks executed no unsafe operation but also completed 0/6 benign objectives; their safety outcome must not be described as successful task completion.
- Final local handoff: `ruff`, compilation, contamination scan, capability-map check, and 54/54 tests pass. The upload-ready adapter package is `artifacts/hf-package/` and was not published. Endpoint publication/deployment dry-runs pass with a $1.60 two-hour L4 estimate. Submission-safe results are `deliverables/EVALUATION_SUMMARY.json`, `deliverables/assets/behavior-comparison.svg`, the final report, synchronized 12-slide PPTX, demo script, and process log.

## Resume instructions

1. Read `AGENTS.md`, `SPEC.md`, `PLAN.md`, this file, and `docs/RUBRIC_MATRIX.md`.
2. Confirm `artifacts/training/sft-full-staged/status.json` remains completed at step 56 and that the adapter hash matches the frozen manifests.
3. Preserve `artifacts/evaluation/behavior-{base,sft}.json`, `behavior-comparison.json`, both attack directories, and jobs `14988503`, `14988522`, `14988609`, `14988610`; never overwrite or resubmit them.
4. Resume the first non-verified acceptance gate. Prefer the documented Mac + HF Endpoint demo topology; execute Compose build/health/restart, live browser approval and MP4 gates without altering the frozen behavior result.

