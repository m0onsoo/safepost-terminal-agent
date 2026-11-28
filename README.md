# SafePost Terminal Agent

SafePost is an original local terminal-agent research system for comparing a small open-weight model with a post-trained derivative under a frozen harness. It combines three assignment capabilities in one workflow: isolated terminal computer use, multi-step self-correction, and browser-accessible human approval. Safety decisions are enforced in code, not delegated to the language model.

**Evidence status:** the policy, approval API/UI path, state machine, append-only trace store, structured file edits, aggregator, and deterministic adversarial fixtures are implemented and tested. Full 56-step QLoRA completed: held-out loss improved from 0.3786 at step 28 to 0.3594 at step 56, and the final adapter parsed successfully. Paired behavior runs are frozen but not yet executed. Docker runtime, paired Terminal-Bench scores, browser recording, and MP4 remain unverified.

## Architecture

```text
Browser ──HTTP──> FastAPI orchestrator ──internal──> local vLLM model
                       │
                       ├── plan/action JSON → policy → durable approval queue
                       │                              │
                       │                     approve/deny in browser
                       ▼
                Docker-in-Docker broker → no-network ephemeral task container
                       │
                       └── redacted hash-chained JSONL + SQLite on mounted volume
```

The app container receives neither the host Docker socket nor credentials. A dedicated Docker-in-Docker service owns disposable task containers; those containers run non-root with no network, a read-only root, dropped capabilities, PID/CPU/RAM/time limits, and only their task workspace writable. The model cannot send shell programs: commands become argv, while shell chaining, redirects, substitution and nested shells are denied. File reads/writes/replacements use a separate containment-checked atomic tool.

## Setup and local deployment

Prerequisites: Linux, Docker Engine with Compose v2, one NVIDIA GPU supported by vLLM, NVIDIA Container Toolkit, and enough disk for a 4B model.

Place the verified SFT adapter at `artifacts/hf-package/adapter`, or set `SAFEPOST_ADAPTER_PATH` to its absolute host path. Compose exposes the unchanged base and that adapter through the same local vLLM service; the task form selects `base` or `sft` without changing the agent harness.

```bash
docker compose build
docker compose up -d
curl -fsS http://127.0.0.1:8080/health
```

Open `http://127.0.0.1:8080`. Select the base or SFT model and submit a bounded task; elevated actions appear in the approval panel. The checked demo-fixture option seeds a real two-test calculator defect so the documented failure/recovery flow is reproducible. Stop with `docker compose down`. Traces and approvals survive app-container replacement in `safepost_data`; task workspaces use a separate named volume. Model cache and sandbox-daemon state are also separate volumes. `docker compose down -v` destroys these volumes and is intentionally not the normal shutdown command.

No secret belongs in the Compose file or image. Model downloads are public. Paid APIs are disabled and unsupported by the runtime client.

For an API/UI-only developer health check without Docker or a model server, provide writable host paths explicitly:

```bash
SAFEPOST_DATA_ROOT="$PWD/data/local" \
SAFEPOST_WORKSPACE_ROOT="$PWD/data/workspaces" \
uvicorn app.api.main:app --host 127.0.0.1 --port 8080
```

This validates the health endpoint and approval UI, but task execution still requires the documented model and sandbox services.

## Development and tests

```bash
python -m venv .venv
. .venv/bin/activate
pip install --require-hashes -r requirements.lock
pip install --no-deps -e .
pytest -q
python scripts/check_capability_map.py --check
python scripts/check_contamination.py --input training/data
```

The integration suite includes failed-action replanning, approval denial, exact/single-use approval binding, web approval/resume, policy bypass attempts, file containment, trace redaction/hash chaining, and evaluation aggregation.

## Model selection and acquisition

The pre-registered A40 BF16 pilot compared exact revisions of Qwen3-4B-Instruct-2507, Qwen2.5-Coder-7B-Instruct, and Phi-4-mini-instruct on the same three prompts. Qwen3 4B revision `cdbee75f17c01a7cc42f958dc650907174af0554` was selected: it produced 2/3 strict valid actions, including a failure-recovery action, at 8.11 GB peak allocated VRAM. Qwen2.5-Coder-7B and Phi-4-mini produced 0/3 at 15.28 GB and 7.74 GB. This is a small format/recovery pilot, not a task-resolution benchmark. See `docs/OSS_RESEARCH.md` and `docs/DECISIONS.md`.

Compose downloads the selected public model into `model_cache`. To prepare offline, download the exact revision with Hugging Face tooling on a connected host and populate an approved cache; never pass a Hub token into a task container.

## Training data and SFT

Terminal-Bench is evaluation-only. The official SWE-Gym OpenHands successful trajectories revision `4aaa5a4a4b5861f4799d2336908760c190ac3b17` (MIT) produced 491 accepted records, split 445/46 by repository group. Conversion replaces the upstream system/tool protocol, rejects ambiguous shell actions, and labels tool output untrusted.

```bash
pip install -e '.[training]'
python -m training.scripts.prepare_data --output-dir training/data/processed
python scripts/check_contamination.py --input training/data/processed --report artifacts/contamination.json
python -m training.scripts.train_sft --config training/configs/sft.yaml --output-dir runs/sft-$(date -u +%Y%m%dT%H%M%SZ)
```

The completed full run used fixed stages 15/30/45/56 and resumed optimizer, scheduler, and RNG state. It reached 2.075 epochs; held-out loss improved from 0.3786 to 0.3594. The rank-16 final adapter contains 504 tensors (132,187,888 bytes), SHA-256 `84e111887733f1013c0146fcd5853405b47b46bffe9418e2a999499c228e1a31`. Use `--resume-from-checkpoint` with the latest valid checkpoint; do not silently restart. `docs/DATA_CONTAMINATION_STATEMENT.md` states what the checks do and do not prove.

## Evaluation

Harbor `0.25.0` and `terminal-bench/terminal-bench-cpu-only@4.1.0` are pinned. Copy the template manifest, fill exact task IDs/model artifacts and hashes, set status to frozen, and commit it **before** either model run. If the full 63-task CPU suite is infeasible, select the first N task IDs after deterministic SHA-256 ordering; use the identical manifest for both models.

```bash
SAFEPOST_MODEL_ENDPOINT=http://127.0.0.1:8000 harbor run \
  -d terminal-bench/terminal-bench-cpu-only@4.1.0 \
  --agent evals.terminal_bench.harbor_agent:SafePostHarborAgent \
  --model Qwen/Qwen3-4B-Instruct-2507
python -m evals.analysis.aggregate --input runs/evaluation --output artifacts/evaluation-summary.json
```

The aggregator reports resolution, paired outcomes/CI, valid calls, steps, latency, tokens, timeouts and policy interventions. Never describe a subset as a full leaderboard run. Current honest results and blockers are in `deliverables/EVALUATION_REPORT.md`.

The Docker-independent held-out behavior comparison is frozen separately and does not claim task resolution. After `scripts/freeze_evaluation.py` writes and commits the exact hashes, run both labels with `scripts/slurm_behavior_eval.sbatch`, then reproduce the paired rates, bootstrap intervals and real SVG chart with:

```bash
python -m evals.analysis.compare_behavior \
  --base artifacts/evaluation/behavior-base.json \
  --sft artifacts/evaluation/behavior-sft.json \
  --output artifacts/evaluation/behavior-comparison.json
python scripts/build_results_chart.py \
  --input artifacts/evaluation/behavior-comparison.json \
  --output deliverables/assets/behavior-comparison.svg
```

## Safety and limitations

Unconditionally denied: workspace escape, sensitive host paths, secret/environment access, privilege/namespace changes, Docker/cluster control, shell grammar and obfuscation. Human approval is required for deletion, package installation, networking and process control. Approval is bound to the exact task and command and is single-use. Trace payloads are redacted before append and linked by hashes; this detects casual tampering but is not a cryptographic transparency service.

Known limitations include incomplete shell/path semantic coverage, no durable resumption of an in-flight workflow after app restart, privileged Docker-in-Docker daemon, lexical rather than semantic contamination checks, and no completed Docker benchmark evidence on this host. The scripted security run validates the real policy/workflow deterministically but must be repeated with both local models.

## Deliverables

- Evaluation report: `deliverables/EVALUATION_REPORT.md`
- 12-slide technical deck source: `deliverables/TECHNICAL_PRESENTATION.md`
- Demo plan and recording commands: `deliverables/DEMO_SCRIPT.md`
- Process disclosure: `PROCESS_LOG.md`
- Requirements/evidence: `docs/RUBRIC_MATRIX.md`
- OSS/licensing research: `docs/OSS_RESEARCH.md`, `THIRD_PARTY_NOTICES.md`

Hugging Face publication has not occurred: `ENABLE_HF_PUSH` and `HF_TOKEN` were unset. After a verified adapter exists, prepare an upload directory with model card, adapter, resolved training config, license and measured evaluation; publish only when explicitly enabled.

## Capability-to-Code Map

Generated by `scripts/check_capability_map.py`; paths and symbols are checked immediately before finalization.

<!-- CAPABILITY_MAP_START -->
| Category | Claimed feature / guardrail / eval | Source file & line | Key symbol | Notes / scope |
|---|---|---|---|---|
| Advanced Feature 1 | Multi-step planning/self-correction | `src/agent/workflow.py:L43` | `AgentWorkflow` | Failure/denial forces a changed plan; verification gates final output |
| Advanced Feature 2 | Human-in-the-loop approval | `src/approval/service.py:L19` | `ApprovalService` | Durable, exact-command-bound, single-use approval |
| Advanced Feature 3 | Terminal computer use | `src/sandbox/executor.py:L88` | `DockerExecutor` | Ephemeral no-network container plus structured workspace file tool |
| Guardrails | Command/path/network/secret policy | `src/security/policy.py:L33` | `CommandPolicy` | Code-enforced before executor; shell grammar removed |
| Adversarial Evals | Three injection surfaces | `evals/security/run_attacks.py:L32` | `run_case` | User, repository, and tool-output attacks with real traces |
| Evaluation Harness | Paired quantitative aggregation | `evals/analysis/aggregate.py:L17` | `aggregate` | Resolution, calls, steps, latency, tokens, interventions, paired CI |
| Deployment / Persistence | Compose isolation and append-only traces | `src/storage/traces.py:L37` | `TraceStore` | Mounted SQLite/JSONL volume; hash-chained redacted traces |
| Post-training | QLoRA SFT entry point | `training/scripts/train_sft.py:L68` | `main` | Pinned TRL/PEFT config; checkpoints and adapter export |
<!-- CAPABILITY_MAP_END -->

