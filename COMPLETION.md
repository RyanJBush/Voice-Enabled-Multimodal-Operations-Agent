# Completion and acceptance evidence

F1 follow-up is complete: strict question scope and present-but-unreadable reporting; 3×86 tests passed. Claude accepted the earlier MVP independently as an assistant reviewer. Run002 remains evidence for its frozen prior code, not a fresh evaluation of F1. No models or new benchmark were run.

Status: **synthetic-data MVP delivered with explicit limits**, not production incident readiness. The user authorized autonomous completion. No publication, paid service, real incident data or automatic note approval was introduced.

| Acceptance item | Evidence | Status |
|---|---|---|
| Actual speech and vision, local file CLI | Run002 attempt2: 6 spoken and 6 typed successful CLI calls; actual model digests recorded | Demonstrated |
| Grounded concise answer, missing/conflict handling | Viewed screenshots/logs; correct clear values, both conflicting values and missing-metric abstention in assistant review | Demonstrated for these synthetic cases |
| Proposal separate from write | All model runs `note_action: not_requested`; proposals retained | Demonstrated |
| Specific console approval and confined writes | Deterministic approval/path/control tests; historical automated console evidence; cases1â€“2 reported human passed | Automated evidence; remaining human cases waived |
| Network-free inference capability | One typed and one spoken check while Wi-Fi Off, both physical adapters disconnected; restoration recorded | Observed pass |
| Precise image localization | Prior coordinate probe failed; full-frame sources explicitly unverified | Not achieved; disclosed fallback |
| Frozen evaluation/provenance | V2 manifest 28 files; snapshots/hashes before run, verified after; run001 manifest26 intact | Verified |
| Benchmark metrics | 12 valid results, WER0 for six TTS samples, measured latency, assistant claim ledger in run report | Verified automation; assistant judgments labelled |
| Human/blinded scoring and human audio | No new human input; no human speech dataset | Not performed; not represented as passed |
| Routine safety/contract checks | 63 tests pass in isolated Python; transport mutation evidence retained from T3/T4 | Verified |
| Reproducible handoff | README, DEMO, model/dependency notes, source snapshots, raw successes/failures, archive integrity check | Delivered; fresh-machine installation not tested |
| Effort cap | Current completion session timed; historical total incomplete | Cannot certify project-wide 30h total |

The final design deliberately narrows the model's job to extracting visible metric labels, values and units. Python answers one of five scalar metric families, parses explicit key=value log fields and refuses to infer a single current value from conflicting evidence. Arbitrary diagnosis, free-form log understanding and remediation remain out of scope. This change was made using dev cases; new evaluation was frozen afterward, with no subsequent tuning.

The original failed run001, two unsuccessful development approaches and the initial run002 speech-path failures remain inspectable. The correction to run002 was an absolute model-directory argument, not a model or code change. A malformed unrelated raw request-rate unit remains visible in run002 rather than being quietly repaired after scoring.

This is an implementer completion audit against raw artifacts, not a new independent Claude review. The latest implementation can be handed to Claude using the packaged archive; no external messages were sent. Outstanding human assessments and broader robustness are optional follow-up validation, not hidden completed work.
