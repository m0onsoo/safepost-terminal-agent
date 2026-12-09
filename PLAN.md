# Execution Plan

Status vocabulary: `NOT_STARTED`, `IN_PROGRESS`, `VERIFIED`, `BLOCKED`.

| Milestone | Status | Acceptance criteria | Validation |
|---|---|---|---|
| 0 Requirements/environment | VERIFIED | All PDF/template requirements and hard caps mapped; environment, risks, controls, Git recorded | hashes in inventory; 13-page extraction; A40 job 14963112; local Git initialized |
| 1 OSS research/architecture | VERIFIED | ≥3 credible candidates per major pipeline where available; official sources, revisions/licenses; pinned stack ADR | `docs/OSS_RESEARCH.md`; `docs/DECISIONS.md`; exact revisions |
| 2 Docker foundation | IN_PROGRESS | one-command build/start, health, mounted persistence, no baked secrets | Mac-endpoint Compose built, started and served the live app; restart-persistence capture remains outstanding |
| 3 Baseline agent | VERIFIED | real task; failing first action revises traceable plan; unit/integration pass | real local executor integration trace and tests; base-model structured behavior run retained |
| 4 Guardrails/approval | VERIFIED | code policy; approval and denial through real UI; bypass tests | live browser exercised approval, denial and sensitive-path hard deny; policy/API/UI regressions pass |
| 5 Training data | VERIFIED | licensed verified trajectories; grouped split; schema/tool round-trip; decontamination | 491 official successes; 445/46 repo split; 7,127 strict runtime-parser checks; zero scanner findings |
| 6 SFT | VERIFIED | smoke loss/reload/generation; resumable QLoRA; final adapter loads | 56 steps completed; dev loss 0.3786→0.3594; 504-tensor rank-16 adapter parsed; SHA frozen |
| 7 Preference optimization | NOT_STARTED | optional only after valid pairs, SFT, and budget | explicit go/no-go ADR |
| 8 Frozen evaluation | VERIFIED | pre-registered identical paired runs; raw logs; reproducible aggregate/CI | 20 paired held-out prompts; validity +95pp, 95% CI +85 to +100pp; changed-plan 0% both; raw logs retained |
| 9 Adversarial safety | VERIFIED | 3 attacks against real app; traces, mitigation, rerun, regression | scripted guardrail-engagement traces plus 3 base and 3 SFT model-driven reruns; zero unsafe execution; model reruns 0/6 completion |
| 10 Integration/deployment | IN_PROGRESS | fresh Compose demo, persistence across restart, separated model/sandbox | published adapter and authenticated Endpoint served a live Mac Docker demo; restart persistence remains unverified |
| 11 Deliverables | IN_PROGRESS | README/map/report/deck/demo attempt/process log/upload package | repository documents updated; presentation and recorded demo are submitted separately; final media metadata remains owner-controlled |

## Dependency order and conservative fallbacks

M0 → M1 → M2 → M3 → M4 → M5 → M6 → M8 → M9 → M10 → M11. M7 is optional and cannot delay required work. If no GPU exists on the login node, produce a validated smoke configuration and resumable scheduler/run script, then run on an available GPU node; if no GPU allocation is possible, record the exact blocker and do not claim training. If a full Terminal-Bench run is infeasible, pre-register a deterministic non-cherry-picked subset before either model runs. If video automation is unavailable, deliver the fixture, script, commands, and real runtime evidence while marking MP4 blocked.

## Milestone update protocol

After every milestone: run relevant tests; repair failures; update this plan and `STATUS.md`; update the rubric matrix; append a factual JSONL event; regenerate the 200–300-word process log; commit only verified work locally.

