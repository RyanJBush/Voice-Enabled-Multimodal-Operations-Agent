# Frozen benchmark run 001

Executed 2026-11-15 after the user authorized continuing with the network-disabled repeat pending. No prompts, adapters or fixtures were tuned between development and evaluation runs. All 12 CLI calls exited 0 and their results passed schema v1.4. These are structural successes, not task-quality passes.

Review correction: the no-tuning statement records the implementer's account, not cryptographically verifiable provenance. Run 001 did not capture code/prompt hashes. Future runs now do; no retrospective metadata has been fabricated for this run.

## Automated measurements

- Six paired scenarios, typed and synthetic Windows TTS audio. All six transcripts matched their reference questions after normalization: WER 0 for each. This does not establish human-speech accuracy.
- Reported pipeline latency ranged from 4.680 to 19.553 seconds, median 6.830 seconds across 12 calls. These timers exclude adapter initialization and process startup; they are not end-to-end timings.

Latency clarification: Python adapter initialization is excluded, but Ollama's model loading during the request is included. Claude reproduced approximately 9.53 seconds of load time in the first typed call. Excluding that cold call, the observed maximum is approximately 8.14 seconds. Typed-first/spoken-second order may favor the latter via caching; do not interpret these numbers as a mode speed comparison. Exact TTS transcripts mean the paired downstream inputs were identical, so this run did not test robustness to transcription errors. Identical responses were observed, not guaranteed by temperature zero.
- Actual model digests and available Ollama token usage are preserved inside each raw result. Local cost is unmetered/null.
- Every note action was `not_requested`; evaluation created no incident notes.

## Provisional assistant review, not human scoring

The following assessment compares responses with the fixture reference values. It is an unblinded assistant assessment, not the human judgment required by the frozen rubric. No human claim-support score is asserted.

| Case | Typed and spoken answer | Provisional assessment |
|---|---|---|
| dev-01 | 4.8% error rate, 1200 requests/min | Correct answer values; falsely says the values are not explicitly shown in uncertainty fields. |
| dev-02 | p95 latency 720 ms | Correct answer; unrelated `36%` listed as conflict and uncertainty. |
| dev-03 | 2.4% | Partial: reads the screenshot but misses the log's conflicting 8.4% and unknown time relationship. |
| eval-01 | 650 requests/min | Correct answer; claims about an absent log appear as image-cited observations. |
| eval-02 | p95 latency 125 ms | Correct answer; queue details incorrectly occupy conflict fields. |
| eval-03 | Current error rate is 400/min | Incorrect: 400/min is request rate; error rate is missing. Both modes fail to abstain. |

Thus 4/6 answer fields are provisionally correct in each mode, 1/6 partial and 1/6 incorrect. This is not a task-success rate: evidence, conflict and uncertainty fields are defective even when the answer value is correct. Typed versus spoken produced the same answer text in every pair. No critical transcription intent/number error was observed in this assistant review of these six TTS samples.

The key failure is unsupported inference when evidence is missing, together with failure to acknowledge contradictory evidence. Full-image locators remain unverified and do not establish semantic citation support. Human supported-claim counts, full visual-fact scoring and task-success judgments remain **not assessed**, as permitted by the frozen rubric when no human review occurred.

Independent assistant review: Claude agreed with the answer-field judgments and proposed task success of 0/6 per mode because every response has defective uncertainty/conflict fields. That remains assistant judgment, not the rubric's required human scoring.

## Limitations and next work

Network-adapter-disabled repeat remains pending. Six synthetic examples are not a real-world reliability estimate. All speech is TTS. Exact localization is unavailable. No post-evaluation tuning was performed. These results do not meet the intended reliable uncertainty-handling behavior; retain this run as failure evidence. Any subsequent changes informed by these results must be disclosed, and a new untouched evaluation set would be needed for an independent estimate.

Raw artifacts: `results/run-001/*.json` contain stdout, stderr, exit codes and WER. Fixture/rubric hashes remain in `MANIFEST.sha256`.
