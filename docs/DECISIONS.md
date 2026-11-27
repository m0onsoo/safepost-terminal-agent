# Architecture Decision Records

## ADR-000 — Assignment authority and evidence policy

- Status: accepted, 2026-11-26.
- Decision: the assignment PDF and provided Capability-to-Code Map are authoritative references. Runtime claims require actual artifacts; unavailable infrastructure is reported as unverified or blocked, never inferred.
- Alternatives: treat the execution prompt as sufficient; claim planned evidence. Rejected because the PDF contains hard caps and Papa's evidence rule.
- Consequences: all requirements are tracked in `docs/RUBRIC_MATRIX.md`; original inputs remain unchanged.

## ADR-001 — Scope: three deep capabilities

- Status: accepted, 2026-11-26.
- Decision: implement terminal computer use, planning/self-correction, and HITL approval. Do not claim memory, multi-agent, RAG, or hybrid routing.
- Rationale: these capabilities form one cohesive terminal-agent workflow and directly exercise enforceable safety.
- Consequences: persistence is for traces/evaluations, not a long-term-memory claim.

## ADR-002 — Stack selection

- Status: accepted for implementation, 2026-11-26; model choice remains provisional pending pilot.
- Decision: use packaged TRL `v1.17.0` + PEFT `v0.21.3` for QLoRA/SFT, a small project-owned safety/approval state machine, an OpenAI-compatible local model adapter, and Harbor `v0.25.0` with `terminal-bench/terminal-bench-cpu@4.1.0` for official evaluation. Prefer Qwen3-4B-Instruct-2507 only after the identical candidate pilot.
- Alternatives: Axolotl is capable but its current stack/configuration surface is unnecessary; Unsloth is an OOM/throughput fallback; mini-SWE-agent/SWE-agent/OpenHands cannot expose this policy transaction and UI approval lifecycle without invasive wrapping.
- Consequences: core code is limited to differentiating orchestration, safety, traces, provenance and adapters. Exact GPU-compatible pins may change only through a recorded ADR after a smoke test.

## ADR-003 — Evaluation/data boundary

- Status: accepted, 2026-11-26.
- Decision: Terminal-Bench 4.1 CPU-only is evaluation-only and cannot be downloaded into `training/`. Preferred SFT source is the official SWE-Gym OpenHands successful-trajectory release at `4aaa5a4a4b5861f4799d2336908760c190ac3b17`.
- Consequences: freeze the manifest before paired runs; pre-register any subset. Ingestion rejects benchmark terms/canaries and records revision, license and success-evidence type.

