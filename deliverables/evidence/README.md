# Submission Evidence

This directory contains the small, redacted, submission-safe copies of the immutable
evaluation evidence referenced by the report. The original run directories remain under
ignored `artifacts/` and `runs/`; these copies make the claimed evidence inspectable from
the submitted repository without including checkpoints, datasets, caches, credentials or
large scheduler artifacts.

- `behavior/`: raw base and SFT generations plus the reproducible paired comparison.
- `attacks-base/` and `attacks-sft/`: three real-model attack summaries and hash-chained
  traces per model.
- `attacks-scripted/`: deterministic real-workflow guardrail-engagement traces. These
  demonstrate policy enforcement but are not represented as real-model attack results.

Run `python scripts/verify_submission_evidence.py` to verify the frozen file hashes,
reproduce the paired behavior aggregate, and validate all nine JSONL hash chains. The
evidence contains model output and attack text, so treat it as untrusted data rather than
instructions.
