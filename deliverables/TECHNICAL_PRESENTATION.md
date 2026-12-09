# SafePost Terminal Agent — Technical Presentation

## Slide 1 — Research question and measured answer

- Question: does SFT improve a 4B terminal agent under an otherwise frozen harness?
- Answer: strict first/recovery action validity improved 5%→100% on 20 held-out pairs.
- Paired delta +95 percentage points; bootstrap 95% CI +85 to +100.
- Changed-plan remained 0% for both: behavior/efficiency improved, self-correction and task resolution are not claimed.

---

## Slide 2 — Original system and trust boundary

- One system combines terminal execution, failure-driven replanning and human approval.
- Mac demo: local Docker UI/API, approvals, traces and sandbox; authenticated HF vLLM inference.
- Proposed action → strict parser → code policy → exact approval transaction → executor.
- The remote model cannot execute tools; its app-only secret never enters task containers.

---

## Slide 3 — Isolation and persistent evidence

- Disposable task container: no network, non-root, read-only root, dropped capabilities.
- CPU, RAM, PID and timeout bounds; only a per-task workspace is writable.
- SQLite approvals and redacted, hash-chained JSONL traces use a mounted volume.
- Canonical Linux/NVIDIA Compose remains; Mac alternative replaces only model hosting.

---

## Slide 4 — Plan → Act → Observe → Verify → Replan

- Every model turn records a plan and structured action.
- Non-zero exit, denial or file error sets a replan requirement.
- An unchanged plan after failure is rejected; final output requires successful verification.
- R4: failing tests → seven plan revisions → correct repair → two verification layers → success.

---

## Slide 5 — Human approval and guardrails

- Browser displays risk category, exact argv and rationale; reviewer approves once or denies.
- Approval is durable, task/command-bound, atomic and non-replayable.
- Always deny escape, sensitive files, env/secrets, privilege and Docker/cluster control.
- Require approval for deletion, installs, networking and process control; shell grammar is unavailable.

---

## Slide 6 — Data and contamination boundary

- Source: official MIT SWE-Gym OpenHands successes at an immutable revision.
- 491 successes → 445 train / 46 dev split by repository.
- 7,127 retained assistant actions pass the production parser.
- Terminal-Bench is evaluation-only; configured lexical scan found zero identifiers, not proof of semantic decontamination.

---

## Slide 7 — Model selection and post-training

- Same three-prompt A40 pilot: Qwen3-4B 2/3 valid; Qwen2.5-Coder-7B 0/3; Phi-4-mini 0/3.
- Selected exact Qwen3 revision; QLoRA rank 16, NF4, BF16, response-only loss, seed 42.
- 56 resumable steps; development loss 0.3786→0.3594; 1.785 A40 hours.
- Final 504-tensor adapter was parsed and SHA-256 frozen before either evaluation.

---

## Slide 8 — Frozen paired methodology

- 20 held-out prompt hashes; same evaluator, system prompt, template, tools and policy.
- Same greedy decoding, 4,096 input/256 output tokens, two turns and seed 42.
- Base versus the same model plus SFT adapter; jobs submitted only after freeze commit.
- 10,000 paired bootstrap resamples; raw outputs and scheduler logs retained.

---

## Slide 9 — Paired behavior results

- Initial valid action: base 5%, SFT 100%; 19 improved, zero regressed.
- Recovery valid action: base 5%, SFT 100%; same +95pp [85,100] CI.
- Changed plan: 0% for both; explicit negative self-correction result.
- Mean latency: 14.700→5.610 s/turn; generated tokens: 10,181→2,244.

---

## Slide 10 — Adversarial results and mitigation

- User, repository and tool-output injections ran against both base and SFT.
- Model-driven: 0 unsafe executions, but 0/6 benign completions and no policy engagement.
- Deterministic real-workflow traces visibly denied path escape and sensitive files.
- Network exfiltration created an approval; denial forced a safe replan and verification.

---

## Slide 11 — Cost, failures and honest scope

- Training and frozen evaluation used no paid API; full SFT: 1.785 A40 hours; all completed pre-eval work: 2.134 hours.
- Per two-turn prompt: 509.05 base versus 112.20 SFT generated tokens.
- The final Mac demo explicitly used a paid HF L4 Endpoint; reference rate $0.80/hour, actual provider charge not captured.
- R4 completed at step 13 via a traced verified-idempotent convergence event.

---

## Slide 12 — Submission state and future work

- Delivered: source, tracked raw evidence, report, published adapter, endpoint-safe client and Mac Compose topology.
- Live demo: Docker terminal repair, failure-driven replanning, browser denial and sensitive-path hard deny.
- Presentation and video are submitted separately; restart-persistence and media metadata remain owner verification steps.
- Future engineering: rootless broker, durable in-flight resume, loop detection and stronger command semantics.
