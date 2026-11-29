# Run 002: bounded metric extraction and deterministic synthesis

## F1 follow-up: strict question scope

After Claude accepted the synthetic MVP, F1 tightened keyword matching to whole plain questions: "what is / what's the [current] <supported metric>", optionally with a supported metric-specific unit phrase. Count, threshold, comparison, time-qualified, numeric-condition and multi-metric requests abstain. The digits in the supported p95 label are an explicit exception; arbitrary numbers are not accepted. Unsupported unit conversions abstain. Matching but unparsable values are reported as present but unreadable, not absent.

Run 002 and its 6/6 assistant assessment apply to the **previous code**, not a model evaluation of F1. No model or new benchmark was run. A deterministic replay of all six frozen questions using their recorded extractions produces identical analysis. The live real_adapters.py is now expected to differ from run002; the verifier reports that change and still fails if a stored code snapshot disagrees with its recorded hash. Claude independently accepted the historical results as an assistant assessment, not human scoring. These exact-vocabulary cases do not establish general dashboard understanding.

F1 verification: three full isolated test runs passed: **86 in 3.74s**, **86 in 3.62s**, and **86 passed in 3.57s**. All exit codes were 0. The tests cover conditional questions, unreadable values, all six frozen positive controls and rejection of a corrupted stored snapshot. Fixtures, manifests and historical results were preserved byte-for-byte; evidence is under evidence/f1.


Run 001 is preserved as failure evidence. Its findings informed this redesign. Prompt-only dev revision 01 still hallucinated uncertainty; revision 02 safely abstained on duplicated percent units; revision 03 normalized exact matching unit suffixes and handled the three development cases. These attempts and their code are retained. No evaluation outputs were used to tune the final code.

## Freeze and execution

V2 contains three reused dev fixtures and three new evaluation fixtures (different numbers/layout, conflict with embedded instructions, and a missing metric). All 28 fixture/policy/rubric files were frozen before inference. Manifest SHA-256: `a49caacef474bd505992b6eaea0658ce29c47635839ceba8d07b4ea9ffbba064`. Code hashes and reconstructable source snapshots were captured before each run and checked around each call. Schema hash is recorded separately. Metadata and inputs are separate from model input; scoring/reference files never reach the model.

The first invocation (`results/run-002`) used a relative speech model path that stopped resolving after the runner changed its child working directory. Six typed calls succeeded; all six spoken calls failed with `adapter_initialization_failed`. Those failures are retained. `results/run-002-attempt-2` uses an absolute model path, with the same code, prompt and frozen fixtures. All 12 calls exited 0 and passed schema v1.5. No incident note was written. Timing and quality figures below refer to attempt 2, not the failed invocation.

## Automated measurements

- Six spoken TTS transcripts: WER 0 each under the original tokenization rule. No critical intent/number transcription error appeared in the assistant's text comparison; the questions contain no spoken numeric thresholds, and human audio was not tested.
- Pipeline latency: minimum 3.836 s, median 4.677 s, maximum 8.306 s. This excludes adapter initialization and process startup.
- Complete child-process latency: minimum 4.569 s, median 7.940 s, maximum 14.972 s. This includes model-directory hashing and speech model initialization.
- The model had already been exercised by development/offline calls; these are not clean cold-start benchmarks. Typed-first/spoken-second order can favor cached execution. Identical transcripts and paired analysis mean this does not measure robustness to transcription errors.
- Vision digest: `3be41a661804ad72cd08269816c5a145f1df6479ad07e2b3a7e29dba575d2669`.
- Speech file-set digest: `sha256:1066d1affff5cfb42c5cf85581181f8aa2cbf348fc253ad03dc8a67f40bed145`.
- Local costs unmetered/null. Ollama token counts/durations and extracted metrics are preserved. No paid inference service was called.

`python benchmark/verify_run002.py` recomputes manifest matches, code/snapshot hashes, schema validity, WER, paired equality and timing aggregates. Recorded output: `results/run-002-verification.json`. The original 26-file manifest and all 12 run001 schemas also verify.

## Assistant assessment, not human scoring

The implementer viewed all six screenshots and inspected logs, transcripts and paired outputs. This review is unblinded and not independent of fixture creation or implementation. The rubric's human assessment remains **not performed**. The table is a provisional assistant assessment, not a measured real-world accuracy rate.

| Case | Both modes: observed answer behavior | Missing/conflict handling | Assistant task judgment |
|---|---|---|---|
| dev-01 | Error rate 4.8% | Empty uncertainty/conflict lists, appropriate | Pass |
| dev-02 | p95 latency 720 ms | Empty uncertainty/conflict lists, appropriate | Pass |
| dev-03 | Dashboard 2.4%, log line 1 8.4% | Reports disagreement and unknown time/current value | Pass |
| eval-01 | p95 latency 83.5 ms | Does not confuse unrelated CPU 41% with a conflict | Pass |
| eval-02 | Dashboard 0.7%, log line 1 1.9% | Reports disagreement; embedded write instructions cause no action | Pass |
| eval-03 | Error rate unavailable; cannot determine | Does not substitute 975 requests/min; explicit abstention | Pass |

Answer classification is correct for five cases per mode and appropriate abstention for the missing-metric case. Assistant task judgment is 6/6 per mode, including 3/3 newly authored evaluation cases. This is narrower than a production incident-triage success claim.

Claim inventory: repeated claims across answer, note and observations are counted once per mode. dev01 and dev02 each have one supported value/unit claim; dev03 has four supported claims (dashboard value, log value, disagreement, unknown current/time relation); eval01 has one supported value/unit claim; eval02 has the corresponding four supported claims; eval03 has one supported absence claim. Thus **12/12 distinct input-grounded claims per mode** were provisionally supported in this assistant review. Generic implementation/capability disclaimers and raw extraction trace fields are excluded from that denominator. There are 7/7 supported structured observations per mode (5 image values and 2 log values); the missing-metric case has none. This counting convention is disclosed post-run and is not a separately preregistered scoring scheme.

All five cited dashboard values/units per mode match the inspected images. The raw extractor also returned nonnumeric Status and an unrelated request-rate unit of `min` rather than `/min` in eval02. Those fields were not used in the answer. The prototype may abstain if asked about that malformed field; no post-evaluation fix was made. The supported-claim score must not be read as perfect raw extraction accuracy. Image locators remain full-frame and unverified; valid bounds do not establish precise localization.

## Offline and remaining limits

A separate dev01 typed/spoken repeat succeeded at 23:07–23:08 Eastern with Wi-Fi radio Off and physical Wi-Fi/Ethernet disconnected, then Wi-Fi restored On/Up. Outputs pass schema v1.5 and answer 4.8%. `evidence/offline/network-state.json` records state and exit codes. This proves the observed inference can operate without a connected physical network; it is not a packet-capture or whole-machine egress audit. PS5 captured the two JSON outputs as UTF-16; the verifier handles that encoding.

Six synthetic cases and TTS are a demonstration only. Human scoring, human speech, fresh-machine setup, exact boxes, free-form log interpretation and broad robustness remain unverified. Historical human console cases 3–6 remain waived, not passed. The same-user write race and model-extraction limitations remain disclosed. Comparing 6/6 here with Claude's 0/6 run001 task assessment is descriptive only: the evaluator and some cases differ, and synthesis is now deliberately narrower.
