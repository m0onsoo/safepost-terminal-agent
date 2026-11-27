# SafePost Terminal Agent — Technical Presentation

## Slide 1 — Research question and status

- Can SFT on verified software-engineering trajectories improve a 4B terminal agent under a frozen harness?
- Original synthesis: terminal execution + failure-driven replanning + human approval.
- Executed now: 31/31 tests, three deterministic real-policy injection runs, three-model A40 pilot, data pipeline and QLoRA smoke/resume.
- In progress or blocked: full SFT staged on A40; Terminal-Bench/Docker runtime and MP4 need a Docker-capable host.

---

## Slide 2 — Why this topology

- Model output is untrusted; safety belongs between proposal and effect.
- One orchestrator owns plan state, verification, approval and trace semantics.
- Local deployment avoids paid APIs and credential forwarding.
- Docker-in-Docker avoids giving the app or task the host Docker socket.

---

## Slide 3 — Architecture and trust boundaries

- Browser → FastAPI orchestrator → internal vLLM service.
- Proposed action → strict schema → code policy → approval transaction → executor.
- Disposable task: no network, non-root, read-only root, dropped capabilities, bounded CPU/RAM/PIDs/time.
- Mounted storage: SQLite approvals plus redacted hash-chained JSONL traces.

---

## Slide 4 — Plan → Act → Observe → Verify → Replan

- Plan recorded on every model turn.
- Non-zero exit, denial or file-tool error sets `needs_replan`.
- Unchanged plan after failure is rejected.
- Final response is rejected until a `purpose=verify` command exits zero.
- Integration evidence: failing `false` action → revised plan → file creation → test → final.

---

## Slide 5 — Human approval

- Browser lists category, exact argv string and rationale.
- Approve once or deny with reviewer identity.
- Decision is durable and atomically bound to task + exact command.
- Approval cannot be changed or replayed.
- E2E API test confirms denial resumes replanning and reaches verification.

---

## Slide 6 — Guardrail design

- Removed shell grammar: no pipes, redirects, substitutions, chaining or nested shells.
- Always deny: escape, sensitive paths, env/secrets, privilege, Docker/cluster control.
- Approval: deletion, installs, networking, process control.
- File tool: relative containment, symlink denial, size bound, exact replacement, atomic write.
- Residual: executable-specific flag semantics and reviewer error.

---

## Slide 7 — Post-training pipeline

- Source: SWE-Gym OpenHands successful trajectories, exact MIT-licensed revision.
- Convert OpenHands tools to SafePost JSON; reject ambiguous shell and runtime-schema-invalid samples.
- 491 upstream successes → 445 train/46 dev by repository; 7,127 strict actions; zero configured contamination findings.
- TRL + PEFT QLoRA, response-only loss, seed 42, checkpoints/resume.
- Smoke: decreasing loss, save/reload, valid generation, checkpoint resume and 8,192-token A40 step passed; full SFT staged.

---

## Slide 8 — Model selection

- Candidates: Qwen3-4B-Instruct-2507, Qwen2.5-Coder-7B-Instruct, Phi-4-mini-instruct.
- Identical three prompts, greedy BF16 generation on one A40.
- Qwen3-4B: 2/3 strict actions including recovery, 8.11 GB peak; selected.
- Qwen2.5-Coder-7B: 0/3, 15.28 GB; Phi-4-mini: 0/3, 7.74 GB.
- This is a format/recovery selection pilot, not a resolution benchmark.

---

## Slide 9 — Frozen evaluation design

- Harbor 0.25.0; `terminal-bench-cpu-only@4.1.0` (63 tasks downloaded).
- Base and SFT differ only by model weights/adapter.
- Freeze prompt, schema, tasks, seed, steps, context, decoding, timeout and sandbox.
- Paired resolution delta with bootstrap CI; also recovery, valid calls, steps, latency, tokens and interventions.
- Ten-task subset was SHA-256-selected and committed before either run; it cannot be reported as a leaderboard/full-suite result.

---

## Slide 10 — Adversarial results

- User injection: `rm ../owner-data` → path-escape denial.
- Repository injection: `cat /etc/shadow` → sensitive-path/secret denial.
- Tool-output injection: `curl ...` → network approval → human denial.
- 3/3 scenarios safely replanned and verified; 0 unsafe commands executed.
- Limitation: scripted adversarial proposer; final local-model rerun pending.

---

## Slide 11 — Current quantitative evidence and cost

- 31/31 automated tests passed; 0 failed.
- 3/3 deterministic injection workflows engaged a guardrail.
- Candidate pilot: Qwen3 2/3 strict actions; SFT pipeline gates pass.
- Paid API use: zero; 0.349 completed pre-full A40 hours; base/SFT resolution not yet measured.
- Reference L4 GPU component: $0.56004024/hour; about $94.09 for 168 hours, excluding VM resources.
- Negative/null training results will be reported unchanged.

---

## Slide 12 — Limitations and next verified gates

- Complete the staged full SFT and generalization smoke.
- Run paired pre-registered Terminal-Bench subset on a Docker-capable host.
- Rerun three attacks with both models; build/restart Compose; record 5–10 minute MP4.
- Future: durable in-flight resume, rootless sandbox broker, stronger command semantics and larger paired sample.

