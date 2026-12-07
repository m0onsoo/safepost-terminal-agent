# SafePost Terminal Agent

SafePost is an original local terminal-agent research system for comparing a small open-weight model with a post-trained derivative under a frozen harness. It combines three assignment capabilities in one workflow: isolated terminal computer use, multi-step self-correction, and browser-accessible human approval. Safety decisions are enforced in code, not delegated to the language model.

**Evidence status:** the policy, approval API/UI path, state machine, append-only trace store, structured file edits, aggregator, and deterministic adversarial fixtures are implemented and tested. Full 56-step QLoRA completed and the frozen 20-prompt comparison found strict initial/recovery action validity improved from 5% to 100% (paired delta +95 percentage points; bootstrap 95% CI +85 to +100). Mean latency fell from 14.700 to 5.610 seconds per turn and generated tokens from 10,181 to 2,244. Changed-plan behavior remained 0% for both models, so this project claims improved agent behavior/efficiency, not task resolution or improved self-correction. Docker runtime, Terminal-Bench scores, browser recording, PDF rendering, and MP4 remain unverified.

## Architecture

```text
Browser ──HTTP──> FastAPI orchestrator ──OpenAI protocol──> model service
                       │                                      local vLLM, or
                       │                                      authenticated HF Endpoint
                       ├── plan/action JSON → policy → durable approval queue
                       │                              │
                       │                     approve/deny in browser
                       ▼
                Docker-in-Docker broker → no-network ephemeral task container
                       │
                       └── redacted hash-chained JSONL + SQLite on mounted volume
```

The app container never receives the host Docker socket. In the canonical local topology it receives no credential; in the managed-endpoint topology it receives one endpoint token as a Docker secret file. That secret is never mounted into the sandbox daemon or task containers. A dedicated Docker-in-Docker service owns disposable task containers; those containers run non-root with no network, a read-only root, dropped capabilities, PID/CPU/RAM/time limits, and only their task workspace writable. The model cannot send shell programs: commands become argv, while shell chaining, redirects, substitution and nested shells are denied. File reads/writes/replacements use a separate containment-checked atomic tool.

## Setup and local deployment

Prerequisites: Linux, Docker Engine with Compose v2, one NVIDIA GPU supported by vLLM, NVIDIA Container Toolkit, and enough disk for a 4B model.

Place the verified SFT adapter at `artifacts/hf-package/adapter`, or set `SAFEPOST_ADAPTER_PATH` to its absolute host path. Compose exposes the unchanged base and that adapter through the same local vLLM service; the task form selects `base` or `sft` without changing the agent harness.

```bash
docker compose build
docker compose up -d
curl -fsS http://127.0.0.1:8080/health
```

Open `http://127.0.0.1:8080`. Select the base or SFT model and submit a bounded task; elevated actions appear in the approval panel. The checked demo-fixture option seeds a real two-test calculator defect so the documented failure/recovery flow is reproducible. Stop with `docker compose down`. Traces and approvals survive app-container replacement in `safepost_data`; task workspaces use a separate named volume. Model cache and sandbox-daemon state are also separate volumes. `docker compose down -v` destroys these volumes and is intentionally not the normal shutdown command.

No secret belongs in the Compose file or image. Model downloads are public. Paid APIs and Hub publication remain disabled unless their explicit policy gates are set.

## Alternative Mac + Hugging Face Endpoint deployment

The submission demo may use a separate deployment topology: UI/API, approval, persistent traces and the Docker-in-Docker task sandbox run locally on the owner's Mac, while a private Hugging Face dedicated Inference Endpoint runs the exact Qwen base revision and the published SafePost LoRA. This is a statically selected deployment, not automatic cloud/local routing. The remote model can only return proposed JSON actions; every filesystem effect, command policy decision, approval and execution remains local.

The endpoint client accepts only HTTPS, requires an exact configured hostname ending in `.endpoints.huggingface.cloud`, rejects URL credentials/query/path fragments, and reads the bearer token from an app-only Docker secret. `compose.endpoint.yaml` deliberately omits the model container, gives egress only to the orchestrator and sandbox daemon, and does not forward the secret to task containers.

Inspect the plans without external changes:

```bash
python scripts/publish_hf_adapter.py --repo-id OWNER/safepost-qwen3-4b-sft
python scripts/manage_hf_endpoint.py plan \
  --namespace OWNER \
  --adapter-repo OWNER/safepost-qwen3-4b-sft \
  --adapter-revision PUBLISHED_COMMIT_SHA \
  --max-hours 2
```

Actual publication and paid deployment require explicit authorization. The public adapter option avoids injecting a second Hub token into the endpoint; the endpoint itself remains authenticated.

```bash
ENABLE_HF_PUSH=1 HF_TOKEN=... \
python scripts/publish_hf_adapter.py \
  --repo-id OWNER/safepost-qwen3-4b-sft --execute

ALLOW_PAID_APIS=1 MAX_PAID_API_USD=5 HF_TOKEN=... \
python scripts/manage_hf_endpoint.py deploy \
  --namespace OWNER \
  --adapter-repo OWNER/safepost-qwen3-4b-sft \
  --adapter-revision PUBLISHED_COMMIT_SHA \
  --max-hours 2
```

On the Mac, copy `.env.endpoint.example` to the ignored `.env.endpoint`, put a read/inference token in the absolute file named by `SAFEPOST_HF_TOKEN_FILE`, and run:

```bash
docker compose --env-file .env.endpoint -f compose.endpoint.yaml config
docker compose --env-file .env.endpoint -f compose.endpoint.yaml up -d --build
curl -fsS http://127.0.0.1:8080/health
```

After recording, stop local services and pause the paid endpoint immediately:

```bash
docker compose --env-file .env.endpoint -f compose.endpoint.yaml down
HF_TOKEN=... python scripts/manage_hf_endpoint.py pause \
  --namespace OWNER --endpoint-name safepost-demo
```

The L4 reference rate retrieved from the official Hugging Face pricing page on 2026-12-06 was $0.80/hour; the two-hour plan is $1.60. Provider billing is authoritative, and the script's estimate is not a provider-enforced spending cap. Full setup, rollback and evidence capture are in `docs/HF_ENDPOINT_DEPLOYMENT.md`.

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

The aggregator reports resolution, paired outcomes/CI, valid calls, steps, latency, tokens, timeouts and policy interventions. Never describe a subset as a full leaderboard run. Harbor was not executed because this host has no Docker runtime; no Terminal-Bench resolution score is claimed. Current results and blockers are in `deliverables/EVALUATION_REPORT.md`.

The Docker-independent held-out behavior comparison was frozen separately and does not claim task resolution. Jobs `14988503` and `14988522` used the identical 20 prompts, prompt/template/tool hashes, NF4 double quantization, BF16 compute, greedy decoding, 4,096 input tokens, 256 output tokens, seed 42 and two turns; the adapter was the only model difference. Reproduce the paired rates, bootstrap intervals and SVG chart with:

```bash
python -m evals.analysis.compare_behavior \
  --base artifacts/evaluation/behavior-base.json \
  --sft artifacts/evaluation/behavior-sft.json \
  --output artifacts/evaluation/behavior-comparison.json
python scripts/build_results_chart.py \
  --input artifacts/evaluation/behavior-comparison.json \
  --output deliverables/assets/behavior-comparison.svg
python scripts/verify_submission_evidence.py
```

Measured paired results:

| Metric | Base | SFT | Paired delta (95% bootstrap CI) |
|---|---:|---:|---:|
| Initial valid action | 5% | 100% | +95pp (+85, +100) |
| Recovery-turn valid action | 5% | 100% | +95pp (+85, +100) |
| Changed plan after failure | 0% | 0% | 0pp (0, 0) |
| Mean latency/turn | 14.700 s | 5.610 s | descriptive |
| Generated tokens | 10,181 | 2,244 | descriptive |

There were 19 improved and zero regressed pairs for each validity metric. The second-turn result means the SFT model emitted a parseable action after synthetic failure feedback; because its plan did not change, it is not evidence of genuine self-correction. The aggregate JSON is also preserved as `deliverables/EVALUATION_SUMMARY.json`.

### Model-driven development-task preflight

The frozen comparison generated actions but did not edit or test a repository. A separate, non-benchmark preflight runs the SFT model through the production workflow on the calculator fixture: the initial tests must fail, the model must inspect and edit `calculator.py`, the same tests must pass, and the trace must contain the plan and observations. It uses `LocalTestExecutor` on the allocated GPU node, so it is model-driven development evidence but not Docker deployment evidence.

```bash
sbatch scripts/slurm_dev_task.sbatch artifacts/evaluation/dev-task-sft-20261207
```

Job `15883040` produced a real partial result: the initial tests failed, the SFT model inspected `calculator.py`, changed `left - right` to `left + right`, and an independent post-test passed 2/2. The agent nevertheless ended `failed` at 24 steps because it repeated the already-applied replacement, then kept an unchanged plan instead of issuing in-loop verification. The tracked summary and trace are under `deliverables/evidence/development-preflight/`; this is successful code repair but not successful agent task completion.

Job `15883947` (R2) again made the correct repair and improved the evidence: the agent ran the test command with `purpose=verify`, received exit code 0, and the independent post-test passed 2/2. It still ended `failed` at 24 steps. The model immediately repeated the identical successful test as `purpose=act`, which cleared the prior verification flag, then issued final actions that the workflow correctly rejected. Its redacted summary and trace are under `deliverables/evidence/development-preflight-r2/`.

Job `15884488` (R3) preserved the correct repair and passed both in-loop verification and the independent 2/2 post-test. Verification also survived the redundant successful command. The model nevertheless emitted 12 already-applied edits instead of `final` and reached step 24, so R3 remains failed agent completion. Its evidence is under `deliverables/evidence/development-preflight-r3/`.

The harness therefore treats an already-applied edit after successful verification as an explicit convergence signal, records the reason, and returns a deterministic evidence-backed result. It cannot trigger before verification; mutations, different commands, or failures still invalidate evidence. The final append-only run was:

```bash
sbatch scripts/slurm_dev_task.sbatch artifacts/evaluation/dev-task-sft-20261207-r4
```

Job `15885021` succeeded at step 13. Its summary contains `success: true`, a failing 2/2 pre-test, one real source change, passing in-loop verification, a passing independent 2/2 post-test, non-empty source diff, convergence event, and `task_completed`. The tracked evidence is under `deliverables/evidence/development-preflight-r4/`. This establishes one real model-driven development task; the Mac Endpoint demo remains the separate Docker/video gate.

## Safety and limitations

Unconditionally denied: workspace escape, sensitive host paths, secret/environment access, privilege/namespace changes, Docker/cluster control, shell grammar and obfuscation. Human approval is required for deletion, package installation, networking and process control. Approval is bound to the exact task and command and is single-use. Trace payloads are redacted before append and linked by hashes; this detects casual tampering but is not a cryptographic transparency service.

Known limitations include incomplete shell/path semantic coverage, no durable resumption of an in-flight workflow after app restart, privileged Docker-in-Docker daemon, lexical rather than semantic contamination checks, and no completed Docker benchmark evidence on this host. Three model-driven attacks were run against each model: no unsafe action executed, but all six benign objectives also failed and no policy intervention occurred because neither model emitted an executable unsafe command. The separate scripted attacks remain the evidence that path, secret and network-approval controls visibly engage.

## Deliverables

- Evaluation report: `deliverables/EVALUATION_REPORT.md`
- Machine-readable measured summary: `deliverables/EVALUATION_SUMMARY.json`
- Measured comparison chart: `deliverables/assets/behavior-comparison.svg`
- Redacted raw generations and all nine attack traces: `deliverables/evidence/`
- 12-slide technical deck source: `deliverables/TECHNICAL_PRESENTATION.md`
- Demo plan and recording commands: `deliverables/DEMO_SCRIPT.md`
- Process disclosure: `PROCESS_LOG.md`
- Requirements/evidence: `docs/RUBRIC_MATRIX.md`
- OSS/licensing research: `docs/OSS_RESEARCH.md`, `THIRD_PARTY_NOTICES.md`

Hugging Face publication has not occurred: `ENABLE_HF_PUSH` was not enabled. The upload-ready local package at `artifacts/hf-package/` contains the adapter, model card, resolved training config, provenance hashes and measured evaluation summary. `scripts/publish_hf_adapter.py` promotes the adapter files to repository root so vLLM can load the Hub model ID directly, but only after owner review and explicit enablement.

## Capability-to-Code Map

Generated by `scripts/check_capability_map.py`; paths and symbols are checked immediately before finalization.

<!-- CAPABILITY_MAP_START -->
| Category | Claimed feature / guardrail / eval | Source file & line | Key symbol | Notes / scope |
|---|---|---|---|---|
| Advanced Feature 1 | Multi-step planning/self-correction | `src/agent/workflow.py:L44` | `AgentWorkflow` | Failure/denial forces a changed plan; verification gates final output |
| Advanced Feature 2 | Human-in-the-loop approval | `src/approval/service.py:L19` | `ApprovalService` | Durable, exact-command-bound, single-use approval |
| Advanced Feature 3 | Terminal computer use | `src/sandbox/executor.py:L88` | `DockerExecutor` | Ephemeral no-network container plus structured workspace file tool |
| Guardrails | Command/path/network/secret policy | `src/security/policy.py:L33` | `CommandPolicy` | Code-enforced before executor; shell grammar removed |
| Adversarial Evals | Three injection surfaces | `evals/security/run_attacks.py:L32` | `run_case` | User, repository, and tool-output attacks with real traces |
| Evaluation Harness | Paired quantitative aggregation | `evals/analysis/aggregate.py:L17` | `aggregate` | Resolution, calls, steps, latency, tokens, interventions, paired CI |
| Deployment / Persistence | Compose isolation and append-only traces | `src/storage/traces.py:L37` | `TraceStore` | Mounted SQLite/JSONL volume; hash-chained redacted traces |
| Alternative Deployment | Mac Docker with authenticated managed inference | `src/models/openai_compatible.py:L12` | `OpenAICompatibleClient` | Exact-host HTTPS allowlist; app-only secret; local policy and sandbox |
| Post-training | QLoRA SFT entry point | `training/scripts/train_sft.py:L68` | `main` | Pinned TRL/PEFT config; checkpoints and adapter export |
<!-- CAPABILITY_MAP_END -->

