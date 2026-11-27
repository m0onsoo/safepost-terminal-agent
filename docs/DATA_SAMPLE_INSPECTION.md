# Training Data Validation and Sample Inspection

Date: 2026-11-26. Source: `SWE-Gym/OpenHands-SFT-Trajectories`, immutable revision `4aaa5a4a4b5861f4799d2336908760c190ac3b17`, upstream `train.success.oss` split (MIT). The generated files remain ignored from Git.

## Executed checks

- Accepted 491 upstream-success rows and rejected zero rows for insufficient retained actions.
- Removed 2,503 unsupported, shell-ambiguous, or runtime-schema-invalid assistant messages and paired execution results when identifiable.
- Held out the complete `python__mypy` repository group: train is 445 rows/10 groups; development is 46 rows/1 group.
- Parsed all 7,127 retained assistant messages with the same strict SafePost runtime parser.
- Observed train actions: 4,190 file, 1,799 run, 411 final; development: 512 file, 172 run, 43 final.
- Observed train run purposes: 1,390 act and 409 verify; development: 79 act and 93 verify.
- Configured Terminal-Bench/canary lexical scan returned zero findings.
- The custom Qwen ChatML template produced a nonzero assistant mask and excluded system/user content from assistant-only loss.

Two train rows from `getmoto__moto` and two development rows from `python__mypy` were manually inspected at the role/action-summary level. They retained alternating context, structured file actions, argv-compatible run commands, untrusted execution-result labeling, provenance fields, and upstream success evidence. No benchmark material was introduced during inspection.

## Known limitations

Median serialized conversation content is large (47,148 train characters; 61,037 development characters), and maxima exceed 200,000 characters. The 8,192-token full configuration will therefore truncate some trajectories. Unsupported-action filtering can remove meaningful intermediate behavior; 34 train and 3 development rows contain no retained final action. Upstream split membership is accepted as success evidence; source repositories were not individually rebuilt. Lexical scans do not prove semantic decontamination or absence from base-model pretraining.
