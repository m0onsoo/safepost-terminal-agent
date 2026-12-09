# Individual Process Log — Requiring Final Owner Accuracy Review

Codex was the primary AI development tool for this solo capstone. It read the Assignment 4 PDF and Capability-to-Code Map, inventoried the USC environment, researched official projects, implemented SafePost, and produced tests and documentation. This describes Codex's work and does not claim that the student personally performed those actions. The owner operated the Mac deployment, approved paid Hugging Face use, and recorded the submission demo.

The project combines a Plan–Act–Observe–Verify–Replan workflow, argv-only command policy, confined file tools, single-use browser approvals, Docker task isolation, and redacted hash-chained traces. Codex wrote the project-specific code. Maintained libraries were pinned rather than copied; versions, licenses, URLs, and adoption decisions are documented in `docs/OSS_RESEARCH.md` and `THIRD_PARTY_NOTICES.md`.

Development was iterative. Training smoke tests exposed obsolete TRL configuration, masked examples, invalid tool actions, and checkpoint issues. The final SWE-Gym conversion retained 491 successful trajectories, split 445/46 by repository, with 7,127 parser-valid actions and zero configured Terminal-Bench lexical findings. QLoRA completed 56 resumable steps, reducing development loss from 0.3786 to 0.3594. Ruff, compilation, Compose validation, evidence checks, and 62 tests passed.

The frozen 20-prompt comparison improved initial and recovery action validity from 5% to 100%, with a +95-point paired delta and 95% bootstrap interval of +85 to +100. Changed-plan remained 0% for both models. The published adapter and authenticated Endpoint then supported a Mac Docker demo of calculator repair, approval denial/approval, and a hard sensitive-file denial. Terminal-Bench resolution and live restart persistence remain unverified.

**What I learned:** schema validity, genuine replanning, task completion, deployment, and safety are different claims and require separate evidence. Negative results and failed runs were most useful when preserved rather than rewritten as success.
