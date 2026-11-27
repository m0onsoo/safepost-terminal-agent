# Risk Register

| Risk | Likelihood/impact | Mitigation | Evidence/status |
|---|---|---|---|
| No GPU on login node | High/High | scheduler-ready resumable QLoRA; smaller approved model and OOM sequence | GPU facts currently unknown |
| Docker absent | High/High | keep Compose/Docker configs testable statically; verify on Docker host | current-node execution blocked |
| Benchmark contamination | Medium/Critical | physical separation, denylist/canary scan, provenance manifest, Terminal-Bench eval-only | policy frozen |
| Unsafe shell bypass | High/Critical | parse/normalize, reject ambiguous shell syntax, deny-by-default risk classes, isolated container | implementation pending |
| Model ignores protocol | Medium/High | strict schema parser, bounded repair, safe failure | implementation pending |
| Insufficient verified trajectories | Medium/High | official released trajectories first; bounded local rollouts; reject unverifiable samples | research pending |
| Training fails/OOM | Medium/High | smoke test and ordered fallback in user specification; checkpoints/resume | pending GPU host |
| Weak statistical power | Medium/Medium | paired tasks, deterministic manifest, confidence intervals, explicit limitations | evaluation pending |
| Missing demo media tools | High/High | deterministic fixture/script; install or use alternate host; never simulate video | ffmpeg/browser absent |
| Dependency/license drift | Medium/Medium | exact pins/revisions and primary-source license review | research pending |
| Secret leakage in traces | Medium/Critical | no env forwarding, redaction before persistence, tests with synthetic secrets | implementation pending |
| Schedule/session interruption | Medium/High | durable status/ledger, job status heartbeat/checkpoints, resume instructions | controls created |

