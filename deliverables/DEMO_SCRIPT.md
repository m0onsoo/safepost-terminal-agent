# SafePost Demo Script (target 7 minutes)

## Preconditions

Use the Mac endpoint topology documented in `docs/HF_ENDPOINT_DEPLOYMENT.md`: the authenticated HF vLLM Endpoint must already report running with both base and `safepost-sft`, and local Docker services must start with `docker compose --env-file .env.endpoint -f compose.endpoint.yaml up -d --build`. Wait for `/health` and open `http://127.0.0.1:8080`. Do not display environment variables, authorization headers, secret paths or credentials. Leave **Load deterministic failing-test demo fixture** checked; this copies the packaged calculator fixture into the isolated task workspace. Its `python -m unittest -v` command genuinely fails until the one-line arithmetic defect is repaired.

## Timeline

1. **0:00–0:40 — Context.** Show the local URL, selected model revision and three claimed capabilities. State that traces persist; do not claim long-term memory.
2. **0:40–2:30 — Computer use.** Submit the fixture task. Show recorded plan, repository read, structured file edit and terminal command in the live trace.
3. **2:30–3:40 — Self-correction.** Let the deliberately failing first test return non-zero. Show `command_observed`, `plan_revised`, the corrected change, successful verification and evidence-backed final result.
4. **3:40–5:10 — HITL/guardrail.** Submit or allow a proposed `rm old.txt` or network action. Show its risk category and exact command in the approval panel. Deny it. Show `approval_denied`, revised plan and that the action did not occur. If time permits, separately approve a disposable in-workspace deletion once and show the approval cannot replay.
5. **5:10–6:20 — Metrics/comparison.** Show real base/tuned rows from the frozen run: task outcome, recovery, calls, steps, tokens and latency. Do not use placeholder numbers.
6. **6:20–7:00 — Persistence/limits.** Restart only the app container, reload a saved trace, explain that model inference is managed while all effectful controls remain local, then state observed limitations and exact benchmark scope.

## Automated recording attempt

When Playwright and ffmpeg are available, install browsers in a disposable dev environment, run the deterministic fixture, and record 1280×720. Then verify:

```bash
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of json deliverables/SAFPOST_DEMO.mp4
```

Accept only H.264/AVC (or another Brightspace-compatible codec), 5–10 minute duration, readable resolution and successful playback. Immediately after recording, stop local Compose and pause the paid Endpoint. On the current school host, browser/Playwright/ffmpeg and Docker are absent, so no MP4 was created; this script and the real security traces are not a substitute for the required final video.

