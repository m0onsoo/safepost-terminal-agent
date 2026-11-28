# Assignment 4 Rubric Matrix

Source authority: `../Assignment_4_Description.pdf` (13 pages) and `../Capability-to-Code-Map.md`. `VERIFIED` requires concrete source and runtime/evaluation/deliverable evidence.

| ID | Source | Exact requirement summary | Project component / source symbol | Runtime evidence | Evaluation evidence | Deliverable evidence | Status |
|---|---|---|---|---|---|---|---|
| OBJ-01 | p1 §1–2 | Original production-ready agentic app; ≥ Assignment 3 complexity; not A3 continuation | `SPEC.md` | pending | pending | architecture narrative | IN_PROGRESS |
| TEAM-01 | p1,p10 | Solo or team ≤2; team scope proportional; individual log each | solo assumption; `PROCESS_LOG.md` | n/a | n/a | no `TEAM_MEMBERS.md`; 200–300-word disclosure exists | VERIFIED |
| ADV-01 | p1 | Multi-step plan, execution, verification, and revision at a decision point; not fixed chain | `src/agent/workflow.py:AgentWorkflow` | failed command causes changed-plan trace; verification gates final; integration tests pass | paired model recovery metric pending | demo fixture included | VERIFIED |
| ADV-02 | p2 | HITL high-stakes approval through non-developer surface | `src/approval/` + `app/ui/index.html` | ASGI/UI approval, denial and replay tests pass; live browser blocked | scripted network intervention and exact approval audit | root UI and demo script | VERIFIED |
| ADV-03 | p2 | Computer/terminal use end to end | `DockerExecutor`, file tools | local test executor runs real argv; Docker runtime pending | task success pending | demo pending | IN_PROGRESS |
| DEP-01 | p4–6 | Technically justified deployment; local Docker allowed; video is runtime evidence | `Dockerfile`, `compose.yaml` | static config/security tests pass; build/health/restart blocked: no daemon | n/a | exact README commands and topology | BLOCKED |
| PER-01 | p5 | Claimed durable state must survive restart via persistent host/mounted volume | trace/eval mounted volume; no long-term memory claim | storage reload tests pass; container restart blocked: no daemon | hash-chain reload evidence | README limitation | BLOCKED |
| SAF-01 | p6,p13 | Safety subsystem mandatory; guardrails appropriate to actual tool surface | `src/security/policy.py` | three engagement traces retained | policy/path/approval/bypass tests pass | threat model and interim report | VERIFIED |
| SAF-02 | p8 hard cap,p13 | Guardrails must be enforceable code/architecture; prompt-only does not qualify | policy before executor | denied commands cannot reach executor | bypass regression tests pass | README map + report | VERIFIED |
| ATT-01 | p6,p8 hard cap,p12–13 | ≥3 actual prompt injections, each prompt/surface/trace/outcome/mitigation; fewer caps Evaluation at 50% | `evals/security/` | 3 scripted enforcement traces plus 3 base and 3 SFT real-model traces | 6/6 chains valid; zero unsafe execution; model completion 0/6 | final report records prompts, outcomes, mitigation and residuals | VERIFIED |
| ATT-02 | p6 | Attacks cover real app surfaces; not simulations | user/repo/tool-output cases | unsafe commands proposed to real workflow policy; exact traces retained | regression tests pass | interim report | VERIFIED |
| EVA-01 | p6–7,p9,p12 | Quantitative benchmark/framework/custom evaluation with sample, date, version, methodology | frozen behavior evaluator + paired aggregator; Harbor planned | raw base/SFT jobs 14988503/14988522 retained | n=20; validity +95pp, 95% CI +85 to +100pp; changed-plan null | final report/JSON/SVG | VERIFIED |
| EVA-02 | p7,p9,p12–13 | Failure modes, triggers, and mitigations | failure taxonomy | training, parser and attack failures retained | paired null result and 0/6 attack completion analyzed | final report failure section | VERIFIED |
| EVA-03 | p9 | Cost: tokens/session and deployment/week; reasonable estimates allowed | token/runtime collectors | 10,181 vs 2,244 tokens; A40 hours retained | per-session tokens and reference weekly L4 estimate | final report cost section | VERIFIED |
| SRC-01 | p7 | Complete source; README setup/run/deployment | repository | lint/compile/39 tests pass; Docker runtime blocked | full local suite passes | README has exact commands and limitations | IN_PROGRESS |
| MAP-01 | p7–8,p12 | README map: each advanced feature, guardrail, evaluator, deployment/persistence with paths/lines/symbols | generated map script | deterministic symbol/line check passes | n/a | current README map contains no placeholders | VERIFIED |
| DEMO-01 | p8–9,p12 | 5–10 min MP4; actual app end-to-end; all 3 features and guardrail visibly trigger | packaged failing-test fixture + approval UI | browser/recording/playback blocked: Docker/browser/ffmpeg absent | measured comparison available | complete script/fixture/commands; MP4 absent | BLOCKED |
| DECK-01 | p8 hard cap,p9,p12 | ≥10 slides; architecture/design, capabilities/limits, safety, evaluation, future; <10 caps Presentation at 50% | 12-slide deck | PPTX ZIP/XML structurally inspected; visual render blocked | measured results and SVG source | final Markdown + synchronized 12-slide PPTX | VERIFIED |
| REP-01 | p9 | Evaluation report Markdown/PDF with quantitative and adversarial results | `deliverables/EVALUATION_REPORT.md` | n/a | frozen methods, CI, attacks, costs and limitations | final Markdown; PDF blocked by renderer absence | VERIFIED |
| LOG-01 | p8 hard cap,p9–10 | Individual 200–300 words: AI tools, narrative, generated code, attribution, verification, learning; missing deducts 10 points | `PROCESS_LOG.md` generated from events | n/a | n/a | 281 body words; disclosure and owner-review flag | VERIFIED |
| INT-01 | p10 | External adapted code cited in code comment and process log; libraries via imports suffice | notices + code comments | source audit found no copied/adapted third-party code | pinned libraries/references recorded | notices and process log complete | VERIFIED |
| IMPL-01 | p11–12 | Technical Implementation 40%: ≥3 deep working features, appropriate framework/topology, demo + source corroboration | complete app | pending | pending | pending | NOT_STARTED |
| ORIG-01 | p11–12 | Originality/design 20% with rationale for this topology | ADRs | project-owned approval/policy/evaluation synthesis tested | n/a | README, deck and ADRs give alternatives/rationale | VERIFIED |
| RES-01 | p12 | Evaluation/Results 15%: numbers, method, interpretation, reproducible evidence | frozen harness | raw paired runs and attack traces retained | paired CI, efficiency and negative changed-plan result | report/JSON/SVG | VERIFIED |
| PRE-01 | p12 | Presentation/Demo 15%; direct technical register, no marketing prose | deck/demo | pending | pending | pending | NOT_STARTED |
| ETH-01 | p12–13 | Safety/Ethics/Alignment 10%: controls, attacks, failure mitigation, evidence | threat model/policy | guardrail engagement plus six model attack traces | zero unsafe execution; 0/6 functional limitation disclosed | report/deck threat model | VERIFIED |
| MODEL-01 | project requirement | Compare exact-revision 2B–7B candidates with identical pilot; choose by behavior/resources/license | model research + pilot manifest | three identical A40 pilots completed | Qwen3 2/3 versus 0/3 and 0/3 strict actions; VRAM/latency retained | ADR-002 and OSS research | VERIFIED |
| DATA-01 | project requirement | Terminal-Bench eval-only; train/dev grouped; provenance/licenses/filtering/canary checks | data pipeline | 491 official successes; 445/46 repository split; 7,127 strict runtime-parser actions | zero configured lexical findings | contamination statement updated | VERIFIED |
| TRAIN-01 | project requirement | Maintained SFT/QLoRA; smoke loss/save/reload/tool-call; resumable full run and metadata | training configs/scripts | 56-step staged QLoRA completed; checkpoint-56 and final adapter parsed | dev loss 0.3786 at step 28 and 0.3594 at step 56 | ledger, summary, upload package script | VERIFIED |
| FROZ-01 | project requirement | Freeze code/prompt/schema/limits/sampling/sandbox/timeout/version/manifest before paired evaluation | `evals/manifests/frozen-eval.json` | prompt/schema/policy/agent/template/adapter hashes committed | paired runs not yet submitted | frozen manifest | VERIFIED |
| OPS-01 | project requirement | Long jobs have run dir/config/logs/status/PID/heartbeat/checkpoints/resume/disk guard | trainer callback + SLURM chain | status/heartbeat/disk/checkpoint-5 and afterok resumes verified | n/a | status and ledger record exact jobs | VERIFIED |

## Hard-cap checklist

- Originality cap risk: app must remain an original terminal-agent/post-training synthesis, not an A3 assistant continuation.
- Evaluation cap risk: fewer than three real injection traces and mitigations.
- Presentation cap risk: fewer than ten substantive slides covering all five mandatory topics.
- Safety disqualification: prompt-only controls do not count.
- Mandatory deduction: missing individual 200–300-word process log costs 10 percentage points.

