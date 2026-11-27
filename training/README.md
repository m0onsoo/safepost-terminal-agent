# Training

See the root README and `docs/DATA_CONTAMINATION_STATEMENT.md`. Terminal-Bench content is forbidden here. The data script downloads only the pinned official SWE-Gym successful split, converts supported actions, rejects ambiguous shell actions, and groups by repository. Inspect samples and verify success provenance before full SFT.

The supplied full config is the frozen staged configuration: Qwen3-4B QLoRA, 8,192 tokens, response-only loss, seed 42 and 56 fixed optimizer steps. Bounded smoke jobs already verified decreasing loss, checkpoint reload, runtime-valid generation, resume and an 8,192-token A40 step; their failures and repairs remain in `docs/EXPERIMENT_LEDGER.md`. Full stages resume at steps 15/30/45 and preserve the same scheduler/config. Apply the documented OOM order rather than silently changing models. Every run requires its own or explicitly shared resumable directory, resolved config, logs, status/heartbeat, dependency versions, GPU facts and final interpretation.

