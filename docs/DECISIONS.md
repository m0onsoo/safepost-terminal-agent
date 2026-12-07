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

- Status: accepted, 2026-11-26.
- Decision: use packaged TRL `v1.17.0` + PEFT `v0.21.3` for QLoRA/SFT, a small project-owned safety/approval state machine, an OpenAI-compatible local model adapter, and Harbor `v0.25.0` with `terminal-bench/terminal-bench-cpu-only@4.1.0` for official evaluation. Select Qwen3-4B-Instruct-2507 revision `cdbee75f17c01a7cc42f958dc650907174af0554`.
- Alternatives: Axolotl is capable but its current stack/configuration surface is unnecessary; Unsloth is an OOM/throughput fallback; mini-SWE-agent/SWE-agent/OpenHands cannot expose this policy transaction and UI approval lifecycle without invasive wrapping.
- Evidence: on the same three prompts and A40 BF16 configuration, Qwen3 produced 2/3 valid strict actions at 8.11 GB peak allocated VRAM. Qwen2.5-Coder-7B produced 0/3 at 15.28 GB; Phi-4-mini produced 0/3 at 7.74 GB. Qwen3 also produced a valid failure-recovery action. The three-prompt suite took 15.83, 8.86 and 15.30 seconds respectively after cached load; exact raw JSON is retained under `artifacts/model-pilots/suite-*.json`.
- Consequences: Qwen3 is now frozen for SFT and base comparison. Core code remains limited to differentiating orchestration, safety, traces, provenance and adapters. A model switch requires a new ADR and repeat pilot.

## ADR-003 — Evaluation/data boundary

- Status: accepted, 2026-11-26.
- Decision: Terminal-Bench 4.1 CPU-only is evaluation-only and cannot be downloaded into `training/`. Preferred SFT source is the official SWE-Gym OpenHands successful-trajectory release at `4aaa5a4a4b5861f4799d2336908760c190ac3b17`.
- Consequences: freeze the manifest before paired runs; pre-register any subset. Ingestion rejects benchmark terms/canaries and records revision, license and success-evidence type.

## ADR-004 — Central claim is agent behavior, not task resolution

- Status: accepted, 2026-11-28, after the frozen paired evaluation.
- Decision: support the central claim only for strict action validity and inference efficiency. Do not claim improved task resolution or self-correction.
- Evidence: on 20 held-out SWE-Gym development prompts, SFT improved both first-turn and recovery-turn validity from 5% to 100% (19 paired improvements, zero regressions; paired bootstrap 95% CI +85 to +100 percentage points). Mean latency per turn fell from 14.700 to 5.610 seconds and generated tokens from 10,181 to 2,244. Changed-plan rate was 0% for both models.
- Alternatives: treat a valid second-turn action as self-correction, or infer task success from format validity. Rejected because the measured plan did not change and no task repository/tests were executed by this evaluator.
- Consequences: reports and slides label this a behavior-format/recovery evaluation. Harbor task resolution remains blocked and future harness improvements must be evaluated as a new experiment without rewriting this frozen result.

## ADR-005 — Mac Docker controls with a managed inference endpoint

- Status: accepted, 2026-12-06; implementation verified statically, live deployment pending explicit publication and paid-API gates.
- Decision: retain the canonical all-local Linux/NVIDIA Compose topology, and add a separate Mac demo topology in which UI/API, approvals, traces and isolated task execution run locally while one authenticated Hugging Face vLLM Endpoint serves the exact base revision and Hub LoRA under two model names.
- Alternatives: SSH tunneling to a transient SLURM node is operationally fragile for a recorded demo; merging and uploading a full 4B model duplicates gigabytes and loses same-server base/LoRA selection; MLX/llama.cpp would change the inference backend and weaken comparability.
- Security rationale: only the orchestrator receives a narrow inference token as a Docker secret. The adapter commit is mounted by the managed Endpoint, so no Hub token is injected into vLLM. The remote host is exact-match allowlisted over HTTPS and cannot execute tools. The sandbox daemon and task containers receive no token, and task networking remains disabled.
- Cost rationale: one AWS L4 was listed at $0.80/hour on 2026-12-06. Dry-run is the default; publication, paid creation and private-adapter runtime access have separate environment gates. Scale-to-zero reduces idle cost but is not represented as a hard budget cap.
- Consequences: endpoint-demo traces are deployment evidence, not additions to the frozen A40 evaluation. README, deck and demo must name the topology and actual publication/deployment status truthfully.

