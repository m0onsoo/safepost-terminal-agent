# Current Status

- Current milestone: **11 — assignment deliverables** (`IN_PROGRESS`); the live Mac demo gates for all three advanced features and one code guardrail have been exercised, while restart persistence and final media metadata remain unverified.
- Last verified action: owner-supplied live Mac traces showed the SFT calculator task run real failing Docker tests, revise plans, replace one source expression, pass the same tests and complete. The browser then denied and approved separate exact-command `rm README.md` requests, and policy hard-denied `cat /etc/shadow` before execution. These interactions were recorded for the separately submitted demo; raw Mac traces have not been copied into tracked repository evidence.
- Active/completed job IDs: full SFT jobs `14963686`, `14963733`, `14963734`, and `14963735` completed checkpoints 15/30/45/56. Behavior base `14988503`, behavior SFT `14988522`, attack base `14988609`, and attack SFT `14988610` produced complete outputs with no exception/OOM/cancellation text. No known long-running job remains active or unaccounted for.
- Next action: complete the final repository checks, optionally capture an app-container restart using an existing task ID, and verify the separately submitted video's duration, codec and playback.
- Decisions: Qwen3-4B exact revision selected after a 2/3 vs 0/3 vs 0/3 strict-format pilot; full SFT is 56 optimizer steps with gradient accumulation 16 and safe stage boundaries. The adapter was published as `m0onsoo/safepost-qwen3-4b-sft` revision `5332756453b591ca3e0f97f0c14da510fa0edc22`. The owner explicitly enabled and used a paid authenticated Endpoint for the Mac demo; all effectful controls remained local.
- Known issues: the school login node still has no Docker daemon, so Harbor/Terminal-Bench resolution remains unmeasured. The Mac demo established live Docker task execution and browser approval, but app-container restart persistence was not reported. Provider billing receipts, raw Mac traces and final MP4 metadata are not tracked. Model-driven attacks executed no unsafe operation but also completed 0/6 benign objectives.
- Final local handoff: submission-safe raw behavior and attack evidence is tracked under `deliverables/evidence/` with `deliverables/EVALUATION_SUMMARY.json` and the final report. The 12-slide presentation source now uses explicit assignment headings for architecture/design, capabilities/limitations, safety/guardrails, evaluation results/metrics, and future improvements. Its regenerated PPTX and the demo script/media are separate course-portal deliverables and are intentionally ignored by Git.

## Resume instructions

1. Read `AGENTS.md`, `SPEC.md`, `PLAN.md`, this file, and `docs/RUBRIC_MATRIX.md`.
2. Confirm `artifacts/training/sft-full-staged/status.json` remains completed at step 56 and that the adapter hash matches the frozen manifests.
3. Preserve `artifacts/evaluation/behavior-{base,sft}.json`, `behavior-comparison.json`, both attack directories, and jobs `14988503`, `14988522`, `14988609`, `14988610`; never overwrite or resubmit them.
4. Do not alter the frozen behavior result. If time permits, add only the missing restart-persistence evidence and verify the separately submitted media metadata.

