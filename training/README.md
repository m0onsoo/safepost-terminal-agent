# Training

See the root README and `docs/DATA_CONTAMINATION_STATEMENT.md`. Terminal-Bench content is forbidden here. The data script downloads only the pinned official SWE-Gym successful split, converts supported actions, rejects ambiguous shell actions, and groups by repository. Inspect samples and verify success provenance before full SFT.

The supplied config is a starting configuration, not a completed experiment. First run a tiny bounded smoke job and record it in `docs/EXPERIMENT_LEDGER.md`; verify loss, checkpoint reload, inference schema and resume. Apply the documented OOM order rather than silently changing models. Every run requires its own directory, resolved config, logs, status/heartbeat, dependency versions, GPU facts and final interpretation.

