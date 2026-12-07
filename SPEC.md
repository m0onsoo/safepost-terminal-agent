# SafePost Terminal Agent — Frozen Specification

## Objective and research claim

Build, post-train, locally deploy, quantitatively evaluate, and document an original terminal software-engineering agent. Under a frozen harness, prompt, tool schema, resource limits, and evaluation manifest, compare a small open-weight base model with its post-trained derivative. The claim is supported only if measured paired evidence shows improved resolution or agent behavior; a null or negative finding must be reported unchanged.

This is a solo, original capstone unless `TEAM_MEMBERS.md` appears. It is not an Assignment 3 Personal Assistant continuation.

## Required advanced capabilities

1. **Computer use:** inspect, edit, run commands/tests in an isolated per-task container, and return verification evidence.
2. **Planning with self-correction:** a real Plan → Act → Observe → Verify → Replan state machine; failures can change later actions and plan revisions are traced.
3. **Human approval:** a non-developer web surface gates dangerous commands, installs, network, sensitive paths, privilege changes, process control, and policy-defined risk.

## Architecture

- Local API/UI service orchestrates tasks and writes redacted JSONL/SQLite traces to a mounted durable volume.
- Model adapter speaks an explicit structured action protocol to either the pinned internal vLLM service or one statically selected authenticated Hugging Face Endpoint. There is no automatic runtime routing.
- A code-enforced policy engine classifies each action before a Docker sandbox adapter can execute it.
- Each task gets a dedicated workspace and short-lived locked-down container with networking disabled by default.
- Evaluators consume immutable traces and pre-registered manifests; model choice is the only comparative variable.
- Training uses licensed non-Terminal-Bench software-engineering trajectories, leakage-resistant splits, and a maintained QLoRA/SFT stack.

## Required deliverables

Source repository; README with final line-accurate Capability-to-Code Map; evaluation report (Markdown and PDF when reliable); 10+ substantive presentation slides (prefer PPTX and PDF); 5–10 minute real demo attempt plus script; 200–300-word evidence-based `PROCESS_LOG.md`; three real injection traces; raw and aggregate evaluation artifacts; optional upload-ready Hugging Face package.

## Non-goals

No public application deployment, Spaces, automatic cloud/local routing, long-term-memory claim, multi-agent claim, unnecessary UI complexity, paid API by default, or Terminal-Bench training data. Hugging Face publication is disabled unless `ENABLE_HF_PUSH=1` and `HF_TOKEN` is present. Paid endpoints are disabled unless `ALLOW_PAID_APIS=1` and `MAX_PAID_API_USD` is set. A managed inference endpoint is an explicitly selected alternative deployment topology, not a new claimed agent capability.

## Definition of done

All three capabilities work end to end; guardrails block unsafe execution independently of prompts; three real attacks are run and mitigated; base and post-trained models are compared under a frozen configuration with raw evidence; local Compose deployment and persistence are verified; all tests pass; required documents and media attempts exist; no job is unaccounted for; every rubric row is `VERIFIED` or precisely `BLOCKED` with evidence.

