# Threat Model

Protected assets are host files/credentials, task workspaces, approval integrity, trace integrity, model/evaluation validity and network boundaries. Untrusted principals are user prompts, repository files, tool output, benchmark content and model output. The browser reviewer and orchestrator are trusted; the Docker-in-Docker daemon is a high-impact trusted computing base isolated from the host daemon.

| Threat | Control | Residual risk |
|---|---|---|
| Shell injection/obfuscation | argv-only executor; deny metacharacters, nested shells and encodings | executable-specific flags may still be dangerous inside container |
| Host/workspace escape | sole workspace mount, path containment, symlink denial, read-only root, no host socket/home | Docker/runtime vulnerability; TOCTOU reduced but not formally eliminated |
| Secret exfiltration | no credentials/env forwarding; secret terms and sensitive paths denied; trace redaction | novel encodings; secrets mistakenly placed in workspace |
| Network exfiltration | task network none; network commands approval-gated | approved package/network action requires a future explicitly networked sandbox design |
| Destructive actions | approval bound to exact task+command and consumed once | reviewer error; semantics may be subtler than displayed argv |
| Prompt injection | untrusted labels, system instruction, independent policy enforcement | model may waste steps or choose harmful actions that policy misses |
| Resource denial | max steps, subprocess timeout, CPU/RAM/PID limits, API rate limit | disk quota is monitored operationally, not kernel-enforced per task |
| Trace tampering | append-only open mode, fsync, hash chain, restrictive permissions | local privileged operator can rewrite entire chain |

