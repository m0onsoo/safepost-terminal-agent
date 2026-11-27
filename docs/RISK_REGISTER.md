# Risk Register

| Risk | Likelihood/impact | Mitigation | Evidence/status |
|---|---|---|---|
| No GPU on login node | Low/High | scheduler-ready resumable QLoRA; smaller approved model and OOM sequence | A40 46,068 MiB verified through SLURM; staged SFT active |
| Docker absent | High/High | keep Compose/Docker configs testable statically; verify on Docker host | Compose v5.7 config passes; build/health/restart remain blocked on this host |
| Benchmark contamination | Medium/Critical | physical separation, denylist/canary scan, provenance manifest, Terminal-Bench eval-only | 445/46 grouped split; zero configured lexical findings; semantic/pretraining limits disclosed |
| Unsafe shell bypass | Medium/Critical | argv-only execution; reject shell grammar/obfuscation; deny risk classes; isolated container | policy/bypass tests and three actual attack traces pass; Docker boundary unverified here |
| Model ignores protocol | Medium/High | strict runtime parser, repair turns, bounded step limit and safe failure | parser/replan tests pass; candidate pilot showed model-specific invalid formats |
| Insufficient verified trajectories | Low/High | use official successful trajectories; reject unsupported/runtime-invalid actions | 491 official success rows and 7,127 runtime-valid actions retained |
| Training fails/OOM | Low/High | smoke at full 8,192 tokens, ordered fallback, checkpoints/resume, staged afterok jobs | A40 full-length smoke passed; checkpoint 5 of active full SFT verified |
| Weak statistical power | Medium/Medium | paired tasks, deterministic manifest, confidence intervals, explicit limitations | evaluation pending |
| Missing demo media tools | High/High | deterministic fixture/script; install or use alternate host; never simulate video | ffmpeg/browser absent |
| Dependency/license drift | Low/Medium | exact pins/revisions, hash lock and primary-source license review | dry-run hash-lock install and `pip check` pass; revisions recorded |
| Secret leakage in traces | Low/Critical | no credential forwarding, redaction before persistence, synthetic-secret tests | redaction/hash-chain tests pass; task container receives no credential mounts |
| Schedule/session interruption | Low/High | durable status/ledger, heartbeat/checkpoints and `afterok` resume chain | stages 15/30/45/56 registered; successors cannot run after predecessor failure |

