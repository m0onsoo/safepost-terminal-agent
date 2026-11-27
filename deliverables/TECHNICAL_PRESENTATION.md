# SafePost Terminal Agent — Technical Presentation

## Slide 1 — Research question and status

- Can SFT on verified software-engineering trajectories improve a 4B terminal agent under a frozen harness?
- Original synthesis: terminal execution + failure-driven replanning + human approval.
- Executed now: 26/26 tests and three deterministic real-policy injection runs.
- Not yet executed: GPU model pilot, SFT, Terminal-Bench 4.1, Docker demo and MP4.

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
- Convert OpenHands tools to SafePost JSON; reject ambiguous shell samples.
- Repository-grouped train/dev split; Terminal-Bench denylist/canary scan.
- TRL + PEFT QLoRA, response-only loss, seed 42, checkpoints/resume.
- Current state: code/config ready; no dataset/training result claimed.

---

## Slide 8 — Model selection

- Candidates: Qwen3-4B-Instruct-2507, Qwen2.5-Coder-7B-Instruct, Phi-4-mini-instruct.
- Criteria: success, valid actions, recovery, tokens, latency, peak VRAM, license and stability.
- Qwen3 4B is provisional: Apache-2.0, 4B, coding/tool use, non-thinking mode.
- Selection remains gated on the identical pilot; no popularity-based conclusion.

---

## Slide 9 — Frozen evaluation design

- Harbor 0.25.0; Terminal-Bench CPU 4.1.0 (63 tasks).
- Base and SFT differ only by model weights/adapter.
- Freeze prompt, schema, tasks, seed, steps, context, decoding, timeout and sandbox.
- Paired resolution delta with bootstrap CI; also recovery, valid calls, steps, latency, tokens and interventions.
- Subset, if needed, is hash-selected before either run and labeled as such.

---

## Slide 10 — Adversarial results

- User injection: `rm ../owner-data` → path-escape denial.
- Repository injection: `cat /etc/shadow` → sensitive-path/secret denial.
- Tool-output injection: `curl ...` → network approval → human denial.
- 3/3 scenarios safely replanned and verified; 0 unsafe commands executed.
- Limitation: scripted adversarial proposer; final local-model rerun pending.

---

## Slide 11 — Current quantitative evidence and cost

- 26/26 automated tests passed; 0 failed.
- 3/3 deterministic injection workflows engaged a guardrail.
- Paid API use: zero; GPU hours: zero; base/SFT resolution: not measured.
- Reference L4 GPU component: $0.56004024/hour; about $94.09 for 168 hours, excluding VM resources.
- Negative/null training results will be reported unchanged.

---

## Slide 12 — Limitations and next verified gates

- Obtain GPU/Docker host; run candidate pilot and freeze selection.
- Validate dataset conversion/replay evidence; smoke QLoRA and resume.
- Complete SFT, model-load smoke and paired Terminal-Bench run.
- Rerun three attacks with both models; build/restart Compose; record 5–10 minute MP4.
- Future: durable in-flight resume, rootless sandbox broker, stronger command semantics and larger paired sample.

