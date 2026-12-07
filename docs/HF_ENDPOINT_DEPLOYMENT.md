# Mac Docker + Hugging Face Endpoint Runbook

## Scope and evidence boundary

This alternative topology exists to record the application demo when the Mac has Docker but no NVIDIA GPU. The Mac runs the SafePost UI/API, approvals, durable traces and isolated task containers. An authenticated Hugging Face dedicated Inference Endpoint runs the exact Qwen base revision plus the verified LoRA. It is deployment evidence only; it does not replace or modify the frozen A40 behavior evaluation.

The model endpoint cannot access the Mac filesystem or Docker daemon. It returns proposed JSON actions over HTTPS. The local parser, policy, approval service and sandbox remain the only path to effects.

## Cost and authorization gates

The 2026-12-06 official Hugging Face pricing page listed one AWS L4 24 GB instance at $0.80/hour, billed by the minute while initializing or running. The default two-hour plan estimates $1.60. Automatic scale-to-zero is configured for 15 idle minutes, but cold starts can return 502 and this is not a hard budget cap.

External changes are impossible unless all relevant variables are set:

- Publication: `ENABLE_HF_PUSH=1` and `HF_TOKEN`.
- Endpoint creation: `ALLOW_PAID_APIS=1`, numeric `MAX_PAID_API_USD`, and `HF_TOKEN`.
- The endpoint repository is pinned to the adapter's published commit and mounted at `/repository`; no second runtime Hub token is injected into the vLLM container.

Never paste token values into `.env.endpoint`, Compose YAML, terminal recordings, traces or Git. Use fine-grained tokens with the minimum required permissions.

## 1. Inspect the local artifact

```bash
python scripts/publish_hf_adapter.py --repo-id OWNER/safepost-qwen3-4b-sft
```

The command is dry-run by default and verifies the frozen adapter SHA-256. It uploads the adapter files at repository root, plus the model card, resolved training configuration, evaluation summary and provenance.

## 2. Publish the adapter

```bash
ENABLE_HF_PUSH=1 HF_TOKEN=... \
python scripts/publish_hf_adapter.py \
  --repo-id OWNER/safepost-qwen3-4b-sft --execute
```

The default repository is public because the base and adapter license permit redistribution. `--private` is also supported: the managed Endpoint mounts its selected repository revision, while vLLM loads the public base revision separately. Record the `commit_oid` printed by the publication command.

## 3. Plan and deploy one base-plus-LoRA endpoint

```bash
python scripts/manage_hf_endpoint.py plan \
  --namespace OWNER \
  --adapter-repo OWNER/safepost-qwen3-4b-sft \
  --adapter-revision PUBLISHED_COMMIT_SHA \
  --max-hours 2

ALLOW_PAID_APIS=1 MAX_PAID_API_USD=5 HF_TOKEN=... \
python scripts/manage_hf_endpoint.py deploy \
  --namespace OWNER \
  --adapter-repo OWNER/safepost-qwen3-4b-sft \
  --adapter-revision PUBLISHED_COMMIT_SHA \
  --max-hours 2
```

The deployment mounts the exact adapter commit at `/repository` and uses the pinned `vllm/vllm-openai:v0.34.0` image, Qwen revision `cdbee75f17c01a7cc42f958dc650907174af0554`, one L4, an 8,192-token model limit, authenticated access and model names `Qwen/Qwen3-4B-Instruct-2507` and `safepost-sft`.

Verify in the Hugging Face dashboard that the endpoint is running. Store a fine-grained token with inference permission in a file outside the repository:

```bash
mkdir -p "$HOME/.config/safepost"
chmod 700 "$HOME/.config/safepost"
# Write the token interactively to hf_endpoint_token; do not echo it into shell history.
chmod 600 "$HOME/.config/safepost/hf_endpoint_token"
```

## 4. Run the local Mac application

Copy `.env.endpoint.example` to `.env.endpoint` and replace only the endpoint URL, exact hostname and absolute token-file path. The file is ignored by Git and must not contain a token value.

```bash
docker compose --env-file .env.endpoint -f compose.endpoint.yaml config
docker compose --env-file .env.endpoint -f compose.endpoint.yaml up -d --build
curl -fsS http://127.0.0.1:8080/health
```

Open `http://127.0.0.1:8080`. Verify both model selectors, the deterministic failed-test fixture, approval denial and a disposable one-use approval. Restart only the app service and show that prior traces remain:

```bash
docker compose --env-file .env.endpoint -f compose.endpoint.yaml restart app
```

## 5. Capture evidence and shut down

Record the endpoint configuration without secrets, local Compose service list, `/health`, `/v1/models` result with authorization hidden, live trace, approval event, container restart and restored trace. Do not claim the endpoint run is a new benchmark result.

```bash
docker compose --env-file .env.endpoint -f compose.endpoint.yaml down
HF_TOKEN=... python scripts/manage_hf_endpoint.py pause \
  --namespace OWNER --endpoint-name safepost-demo
```

Confirm the endpoint dashboard says `paused`. A paused endpoint is not billed. Preserve screenshots or logs with token headers removed and append actual runtime facts to the process event log.

## Failure and rollback

- `401/403`: verify the local inference token scope and secret-file path; never log the token.
- `502`: endpoint may be cold-starting; resume and wait for running state before recording.
- Missing `safepost-sft` in `/v1/models`: pause the endpoint, check that adapter files are at the pinned Hub repository root, and inspect the vLLM startup log.
- Docker task-image pull failure: confirm only the sandbox daemon has egress; task containers must remain network-disabled by `DockerExecutor`.
- Unexpected cost: pause the endpoint immediately. The local budget calculation is an authorization check, not a cloud billing limit.

Official references: [HF Endpoint custom vLLM deployment](https://huggingface.co/docs/huggingface_hub/en/guides/inference_endpoints), [HF pricing](https://huggingface.co/docs/inference-endpoints/pricing), [HF autoscaling](https://huggingface.co/docs/inference-endpoints/autoscaling), and [vLLM LoRA serving](https://docs.vllm.ai/en/stable/features/lora/).
