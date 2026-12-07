# Open-Source Research — 2026-11-26

Only primary project repositories, official documentation, releases, and model/dataset cards were used. “Maintained” means recent official activity was visible on the research date; it is not a security guarantee.

## Training and post-training

| Candidate | Pin / license | Required-capability fit | Decision |
|---|---|---|---|
| [Hugging Face TRL](https://github.com/huggingface/trl/releases/tag/v1.17.0) + [PEFT](https://github.com/huggingface/peft) | TRL `v1.17.0` / Apache-2.0; PEFT `v0.21.3` / Apache-2.0 | Native `SFTTrainer`, conversational data, PEFT/QLoRA, packing, assistant-only loss, deterministic seed, checkpoints and documented resume. | **Adopt.** Smallest transparent maintained stack; pin may move only after a recorded GPU compatibility smoke test. |
| [Axolotl](https://github.com/axolotl-ai-cloud/axolotl/releases/tag/v0.21.0) | `v0.21.0` / Apache-2.0 | QLoRA, multi-turn data, packing, deterministic training and resume. Latest release requires a newer Python/PyTorch-era stack and carries more dependency surface. | Reject for a small single-GPU project; strong alternative on a managed recent image. |
| [Unsloth](https://github.com/unslothai/unsloth) | research-date main / Apache-2.0; use would require commit pin | Fast QLoRA, packing, response-only masking, export; extra model/kernel patch layer. | Conditional OOM/throughput fallback, not initial stack. |
| Official model-author recipes | Model-specific | Accurate for model loading/chat templates, but no discovered recipe covers verified SWE trajectory ingestion, safety integration and paired evaluation end to end. | Use official chat templates inside TRL; do not invent a trainer. |

TRL documents `packing`, `assistant_only_loss`, gradient checkpointing, seeds, safe checkpoints, and resume. PEFT supplies LoRA/QLoRA. Custom training code is limited to provenance validation, format conversion, contamination checks, resolved configuration, and job bookkeeping.

## Agent execution

| Candidate | Pin / license | Fit and extension cost | Decision |
|---|---|---|---|
| [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent/releases/tag/v2.4.6) | `v2.4.6`, commit `a83fcae`; MIT | Lightweight loop, pluggable model/environment, local OpenAI-compatible path and cost limits. Its executor is not centered on a user-facing per-action approval transaction. | Design comparator and optional Harbor adapter dependency; do not copy its executor. |
| [SWE-agent](https://github.com/SWE-agent/SWE-agent) | pin deferred if adopted; MIT | Mature SWE loop and traces; larger than required and difficult to interpose synchronous web approvals without invasive wrapping. | Reject for application runtime. |
| [OpenHands software-agent-sdk](https://github.com/OpenHands/software-agent-sdk/releases) | current releases; MIT | Rich terminal events/sandbox; much heavier than the three-feature scope. | Reject for runtime; ingest compatible licensed SWE-Gym trajectories. |
| [Harbor](https://github.com/harbor-framework/harbor/releases/tag/v0.25.0) | `v0.25.0`; Apache-2.0 | Official evaluator, custom agents, ATIF trajectories, container environments and shared inference connection. | **Adopt for evaluation** with a thin SafePost adapter. |

The application loop is necessarily small and project-specific: every action must pass the same policy transaction used by the UI approval queue, executor, verifier and trace schema. A local state machine is justified. No upstream code is copied; Harbor is used at its package boundary.

## Training environments and trajectories

| Source | Exact revision / license | Evidence and decision |
|---|---|---|
| [SWE-Gym environment](https://github.com/SWE-Gym/SWE-Gym) | HF dataset `bb94ed9e39bbeb96a7fcbfb533b80f25a7fd59cb`; MIT dataset card; Apache-2.0 repository | 2.4K executable tasks across 11 Python repos; official warning requires patching a Git reward-hacking shortcut. Adopt for development/training with repo-grouped splits. |
| [SWE-Gym OpenHands SFT trajectories](https://huggingface.co/datasets/SWE-Gym/OpenHands-SFT-Trajectories) | `4aaa5a4a4b5861f4799d2336908760c190ac3b17`; MIT | 491 published successful trajectories. **Preferred initial SFT source**. Acceptance still requires schema validation, sample inspection and success provenance; published labels are not represented as local replay. |
| [R2E-Gym](https://github.com/R2E-Gym/R2E-Gym) | SFT dataset `63ab4eb37668f8be0104133c21d896bedbcf8404`; dataset card license absent | 8.1K procedural environments and released trajectories are attractive. Reject training/redistribution until license is clarified. |
| Locally generated trajectories | n/a | Bounded local-teacher fallback only if released trajectories are incompatible; each accepted sample needs verifier evidence; no paid teacher by default. |

Terminal-Bench tasks, solutions, tests, traces and identifiers are excluded from training. Training and evaluation directories remain physically separate.

## Evaluation

- [Harbor `v0.25.0`](https://github.com/harbor-framework/harbor/releases/tag/v0.25.0), Apache-2.0, is the harness pin discovered at project start.
- [Terminal-Bench `v4.1.0`](https://github.com/harbor-framework/terminal-bench/releases/tag/v4.1.0), Apache-2.0 at repository level, is the latest stable release discovered. Its official release adds a 63-task CPU-only dataset and verifier/reproducibility fixes.
- Frozen target: `terminal-bench/terminal-bench-cpu-only@4.1.0`. The v4.1.0 release note used the earlier `terminal-bench-cpu` spelling, while the live Harbor 0.25 registry resolves the current `terminal-bench-cpu-only` package; the latter was verified by downloading all 63 tasks. A subset is allowed only if deterministically pre-registered before either model runs. Task-level third-party materials still require review; benchmark content is never committed or used for tuning.

## Model-card comparison and pilot gate

| Model | Exact revision / license | Size/context and fit | Pilot status |
|---|---|---|---|
| [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | `cdbee75f17c01a7cc42f958dc650907174af0554`; Apache-2.0 | 4.0B, native 262K context, coding/tool-use emphasis. A40 pilot: 2/3 strict actions, 8.11 GB peak, valid recovery action. | **Selected.** |
| [Qwen2.5-Coder-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) | `c03e6d358207e414f1eca0bb1891e29f1db0e242`; Apache-2.0 | 7B, 32K, code-specialized. A40 pilot: 0/3 strict actions, 15.28 GB peak; wrapped JSON in code fences. | Reject: lower validity and nearly 2× VRAM. |
| [Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct) | `cfbefacb99257ffa30c83adab238a50856ac3083`; MIT | 3.8B-class, 128K, function calling. A40 pilot: 0/3 strict actions, 7.74 GB peak; code fences/non-string plans. | Reject: format validity despite lowest VRAM. |
| Qwen2.5-Coder-3B-Instruct | research revision; Qwen Research license | Good size/code focus but less straightforward adapter redistribution than Apache/MIT alternatives. | Reject on distribution simplicity. |
| DeepSeek-Coder-6.7B-Instruct | `c5454845c1337f662240991e5f2fa66bd16e33e8`; custom model license | 16K and official example requires remote custom code; older and more supply-chain surface. | Reject. |
| StarCoder2-3B | `2cdb3d30aaa5bf64760cbb2805b6c4ad71da7ae1`; BigCode OpenRAIL-M | 16K base completion model, not instruction/tool tuned. | Reject for invalid-action risk. |

The same three pre-registered prompts, prompt/schema, deterministic decoding and BF16 A40 configuration measured strict valid actions, failure recovery, latency, tokens and peak VRAM. This small format/recovery pilot selected Qwen3; it does not establish task resolution or the central post-training claim. Raw evidence is retained under `artifacts/model-pilots/suite-*.json`.

## Alternative deployment research — 2026-12-06

| Candidate | Official evidence | Decision |
|---|---|---|
| Hugging Face dedicated Inference Endpoint + vLLM LoRA | HF supports authenticated endpoints, custom/managed vLLM images, container arguments, secrets, autoscaling and pause; vLLM supports a Hub model ID in `--lora-modules` and exposes base plus LoRA through the OpenAI API. | **Adopt for the Mac demo topology.** One endpoint preserves base/SFT names while local Docker retains every effectful control. |
| SSH tunnel from Mac to a USC SLURM vLLM job | Technically feasible but depends on a transient compute hostname, job lifetime, VPN and two coordinated terminals. | Reject for recorded-demo reliability. |
| Merged SFT model on Hub | Standard serving is simple, but publishing duplicates the full 4B weights and a second deployment is needed for the base condition. | Reject; publish only the 132 MB PEFT adapter. |
| Apple MLX/llama.cpp conversion | Avoids a paid endpoint but changes engine/quantization and requires an extra adapter conversion/merge path. | Reject before submission because it adds unverified variables. |

Official sources: [HF Inference Endpoint guide](https://huggingface.co/docs/huggingface_hub/en/guides/inference_endpoints), [HF pricing](https://huggingface.co/docs/inference-endpoints/pricing), [HF autoscaling](https://huggingface.co/docs/inference-endpoints/autoscaling), and [vLLM LoRA serving](https://docs.vllm.ai/en/stable/features/lora/). The observed L4 list rate was $0.80/hour; it is a dated reference, not actual billing.

