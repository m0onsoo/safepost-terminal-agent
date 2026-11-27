# Individual Process Log — Requiring Final Owner Accuracy Review

Codex was the primary AI development tool for this solo capstone. It autonomously read the complete 13-page Assignment 4 PDF and Capability-to-Code Map, inventoried the USC HPC environment, researched official upstream projects, implemented the SafePost application, and produced tests and documentation. This disclosure describes Codex’s work; it does not claim that the student personally performed those actions. The owner must review it for submission accuracy.

The implementation combines a Plan–Act–Observe–Verify–Replan state machine, an argv-only command policy, workspace-confined file operations, one-use human approvals, Docker task isolation, and redacted hash-chained traces. Codex wrote this project-specific code. External projects were consumed as pinned libraries or referenced designs rather than copied source; versions, licenses, URLs, and adoption decisions are recorded in `docs/OSS_RESEARCH.md` and `THIRD_PARTY_NOTICES.md`.

Verification was iterative. Ruff, compilation, Compose static validation, and 29 unit/integration tests passed. Three scripted prompt-injection cases executed through the real workflow and engaged path, sensitive-file, and network-approval controls. SLURM established an NVIDIA A40 environment. The pinned official SWE-Gym release yielded 491 accepted successful trajectories, split 445/46 by repository; 8,138 assistant actions passed JSON inspection and the configured Terminal-Bench identifier scan found no findings. An exact-revision Qwen3-4B BF16 pilot loaded at 8.11 GB peak VRAM and exposed a genuine invalid-JSON tool-call failure, which remains recorded rather than repaired in the result.

No paid API, credential, remote push, or model publication was used. Docker runtime, full training, paired Terminal-Bench evaluation, browser recording, and final quantitative claims remain pending. The main lesson is that agent quality and safety require executable evidence: prompt compliance alone cannot replace transaction-bound policy enforcement, adversarial traces, contamination boundaries, or honest failed-run records.

(259 words; generated from `docs/process/PROCESS_EVENTS.jsonl`.)

