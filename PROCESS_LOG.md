# Individual Process Log — Requiring Final Owner Accuracy Review

Codex was the primary AI development tool for this solo capstone. It autonomously read the complete 13-page Assignment 4 PDF and Capability-to-Code Map, inventoried the USC HPC environment, researched official upstream projects, implemented the SafePost application, and produced tests and documentation. This disclosure describes Codex’s work; it does not claim that the student personally performed those actions. The owner must review it for submission accuracy.

The implementation combines a Plan–Act–Observe–Verify–Replan state machine, an argv-only command policy, workspace-confined file operations, one-use human approvals, Docker task isolation, and redacted hash-chained traces. Codex wrote this project-specific code. External projects were consumed as pinned libraries or referenced designs rather than copied source; versions, licenses, URLs, and adoption decisions are recorded in `docs/OSS_RESEARCH.md` and `THIRD_PARTY_NOTICES.md`.

Verification was iterative. Ruff, compilation, Compose static validation, and unit/integration tests passed. Three scripted prompt-injection cases executed through the real workflow and engaged path, sensitive-file, and network-approval controls. SLURM established an NVIDIA A40 environment. The pinned official SWE-Gym release yielded 491 accepted successful trajectories, split 445/46 by repository; 7,127 assistant actions passed the runtime parser and the configured Terminal-Bench identifier scan found no findings. An exact-revision three-model pilot selected Qwen3-4B with 2/3 valid actions at 8.11 GB peak VRAM.

No paid API, credential, remote push, or model publication was used. Staged QLoRA completed 56 steps; development loss improved from 0.3786 to 0.3594, and the final adapter was parsed and hash-frozen. Docker runtime, paired model evaluation, browser recording, and final comparative claims remain pending. The main lesson is that agent quality and safety require executable evidence: prompt compliance alone cannot replace transaction-bound policy enforcement, adversarial traces, contamination boundaries, or honest failed-run records.

(281 body words; generated from `docs/process/PROCESS_EVENTS.jsonl`.)

