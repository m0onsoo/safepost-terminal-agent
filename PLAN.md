# Execution Plan

Status vocabulary: `NOT_STARTED`, `IN_PROGRESS`, `VERIFIED`, `BLOCKED`.

| Milestone | Status | Acceptance criteria | Validation |
|---|---|---|---|
| 0 Requirements/environment | VERIFIED | All PDF/template requirements and hard caps mapped; environment, risks, controls, Git recorded | hashes in inventory; 13-page extraction; A40 job 14963112; local Git initialized |
| 1 OSS research/architecture | VERIFIED | ≥3 credible candidates per major pipeline where available; official sources, revisions/licenses; pinned stack ADR | `docs/OSS_RESEARCH.md`; `docs/DECISIONS.md`; exact revisions |
| 2 Docker foundation | IN_PROGRESS | one-command build/start, health, mounted persistence, no baked secrets | Compose v5.7 static config passed; runtime blocked by missing daemon |
| 3 Baseline agent | IN_PROGRESS | real task; failing first action revises traceable plan; unit/integration pass | scripted real executor trace and tests pass; base-model run pending GPU pilot |
| 4 Guardrails/approval | IN_PROGRESS | code policy; approval and denial through real UI; bypass tests | policy/API UI tests pass; live browser interaction pending |
| 5 Training data | VERIFIED | licensed verified trajectories; grouped split; schema/tool round-trip; decontamination | 491 official successes; 445/46 repo split; 7,127 strict runtime-parser checks; zero scanner findings |
| 6 SFT | VERIFIED | smoke loss/reload/generation; resumable QLoRA; final adapter loads | 56 steps completed; dev loss 0.3786→0.3594; 504-tensor rank-16 adapter parsed; SHA frozen |
| 7 Preference optimization | NOT_STARTED | optional only after valid pairs, SFT, and budget | explicit go/no-go ADR |
| 8 Frozen evaluation | IN_PROGRESS | pre-registered identical paired runs; raw logs; reproducible aggregate/CI | manifests frozen and committed before runs; SLURM submission blocked in current sandbox |
| 9 Adversarial safety | IN_PROGRESS | 3 attacks against real app; traces, mitigation, rerun, regression | 3 workflow/policy traces retained; base/tuned model reruns pending |
| 10 Integration/deployment | NOT_STARTED | fresh Compose demo, persistence across restart, separated model/sandbox | e2e + restart evidence |
| 11 Deliverables | IN_PROGRESS | README/map/report/deck/demo attempt/process log/upload package | interim report, 12-slide PPTX, demo script, README/map exist; final results/media pending |

## Dependency order and conservative fallbacks

M0 → M1 → M2 → M3 → M4 → M5 → M6 → M8 → M9 → M10 → M11. M7 is optional and cannot delay required work. If no GPU exists on the login node, produce a validated smoke configuration and resumable scheduler/run script, then run on an available GPU node; if no GPU allocation is possible, record the exact blocker and do not claim training. If a full Terminal-Bench run is infeasible, pre-register a deterministic non-cherry-picked subset before either model runs. If video automation is unavailable, deliver the fixture, script, commands, and real runtime evidence while marking MP4 blocked.

## Milestone update protocol

After every milestone: run relevant tests; repair failures; update this plan and `STATUS.md`; update the rubric matrix; append a factual JSONL event; regenerate the 200–300-word process log; commit only verified work locally.

