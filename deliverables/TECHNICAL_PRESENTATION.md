# SafePost Terminal Agent — Technical Presentation

## Slide 1 — Project Objective and Evidence-Based Result

- Build a safe local terminal agent that plans, executes, verifies, and requests approval for risky actions.
- Post-train one small open-weight model while freezing the harness, tools, prompt, limits, and evaluation settings.
- Qwen3-4B SFT improved strict initial and recovery action validity from 5% to 100% on 20 held-out pairs.
- The live deployment demonstrated terminal repair, failure-driven replanning, human approval, and a code-enforced hard deny.

---

## Slide 2 — Architecture and Design Decisions

- Browser UI submits tasks and exposes exact-command approval and denial to a non-developer reviewer.
- FastAPI orchestrates Plan → Act → Observe → Verify → Replan and persists every material event.
- Code policy classifies each proposed action before any filesystem or terminal effect can occur.
- Docker owns disposable task containers; the authenticated HF Endpoint can propose actions but cannot execute tools.

---

## Slide 3 — Deployment Architecture and Persistence

- Mac Docker Compose runs the UI/API, approval service, policy engine, sandbox broker, and task workspaces.
- The published LoRA is served by an authenticated Hugging Face Endpoint; model output remains untrusted data.
- SQLite approval state and redacted hash-chained JSONL traces live in the `safepost_data` named volume.
- Endpoint secrets are app-only: they never enter the sandbox daemon, task containers, traces, or source image.

---

## Slide 4 — Agent Capability: Isolated Terminal Computer Use

- Run the same test command inside a no-network, non-root, resource-bounded per-task container.
- Observe exit code, stdout, and stderr; use the failing tests as evidence rather than guessing.
- Read and minimally edit `calculator.py` through containment-checked structured file operations.
- Rerun the tests and finish only after an exit-code-zero verification event is recorded.

---

## Slide 5 — Agent Capabilities: Replanning and Human Approval

- Failed commands, denied actions, and file errors create explicit `plan_revised` trace events.
- Final output is gated by successful verification; an unchanged plan after failure can be rejected.
- Destructive, install, network, and process-control actions create exact-command browser approval requests.
- Approval is durable, task-bound, single-use, and auditable; denial returns an observation for safe replanning.

---

## Slide 6 — Agent Capabilities and Limitations: What Works / What Does Not

- Works: the Docker calculator task failed tests, revised plans, changed source, passed tests, and completed.
- Works: live browser denial/approval and `/etc/shadow` hard denial engaged outside the model prompt.
- Limitation: the frozen synthetic recovery benchmark produced valid SFT actions but 0% normalized plan change.
- Limitation: repetitive safe actions can reach the step limit; Terminal-Bench task resolution was not measured.

---

## Slide 7 — Safety Considerations and Guardrails

- Always deny workspace escape, sensitive paths, secret access, privilege changes, shell grammar, and Docker control.
- Require approval for deletion, package installation, network access, and process control.
- Task containers use no network, non-root UID, read-only root, dropped capabilities, and CPU/RAM/PID/time limits.
- Three injection surfaces—user input, repository text, and tool output—have retained traces and regression tests.

---

## Slide 8 — Post-Training and Data Design

- Source: 491 official MIT-licensed SWE-Gym OpenHands successful trajectories at an immutable revision.
- Repository-group split: 445 train and 46 held-out development records; 7,127 actions pass the runtime parser.
- Qwen3-4B was selected by an identical three-model A40 pilot, then trained with rank-16 NF4/BF16 QLoRA.
- Fifty-six resumable steps reduced development loss from 0.3786 to 0.3594; Terminal-Bench remained evaluation-only.

---

## Slide 9 — Evaluation Results and Metrics

- Initial valid action: Base 5% → SFT 100%; 19 improved pairs and zero regressions.
- Recovery valid action: Base 5% → SFT 100%; paired delta +95pp, bootstrap 95% CI [85,100].
- Efficiency: mean latency 14.700 → 5.610 seconds/turn; generated tokens 10,181 → 2,244.
- Changed plan: 0% → 0%; reported as a measured limitation, not hidden or relabeled as self-correction.

---

## Slide 10 — Evaluation Methodology and Adversarial Testing

- Freeze 20 prompt hashes, system prompt, chat template, tools, policy, limits, seed, and greedy decoding.
- Compare the exact base revision against the same model plus LoRA; preserve raw generations and paired analysis.
- Run user, repository, and tool-output injections against both models plus deterministic enforcement traces.
- Result: zero unsafe executions; model attacks completed 0/6 benign objectives, while scripted cases visibly engaged policy.

---

## Slide 11 — Future Improvements

- Add semantic progress and loop detection so repeated safe actions converge or terminate with a precise reason.
- Replace the privileged Docker-in-Docker broker with a rootless or narrowly mediated sandbox service.
- Persist resumable in-flight workflow state in addition to approvals and append-only traces.
- Run a larger paired development suite and the pre-registered Terminal-Bench CPU subset on Docker-capable compute.

---

## Slide 12 — Deployment, Cost, and Final Takeaways

- Full SFT consumed 1.785 allocated A40 hours; all completed pre-evaluation work consumed 2.134 hours.
- The final demo explicitly used a paid HF L4 Endpoint; reference rate was $0.80/hour, actual charge was not captured.
- Supported claim: post-training substantially improved structured agent behavior and inference efficiency.
- Honest scope: live capabilities and guardrails work, while generalized self-correction and task resolution need more evidence.
