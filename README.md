# Project 15 — Voice-Enabled Multimodal Operations Agent

## Paired quiet and noisy speech

On the current CLI, four synthetic WAVs ran through local Whisper and Granite Vision. Both quiet and noisy metric requests returned the expected 83.5 ms. Both unsupported requests received the appropriate refusal. All four transcriptions had zero word errors. These were two synthesized utterances, each replayed clean and with seeded 10 dB noise. The clean metric WAV is not new: it is the run002 evaluation fixture `benchmark/v2/fixtures/eval-01/question.wav`, reused unchanged. The new inputs are the refusal utterance and the two noisy variants. Their SHA-256 hashes, recomputed by rerunning the preparation script, are in [synthetic-inputs.json](benchmark/speech-v3/synthetic-inputs.json). The results file predates the per-row hash fields: its `evaluator_sha256` identifies the evaluator at commit 78ec9f0, not the current file. **Consented human speech remains unverified.** The [frozen protocol](benchmark/speech-v3/protocol.json) and [synthetic results](benchmark/speech-v3/synthetic-results.json) separate transcription, final metric and refusal outcomes.

From the repo root on Windows, generate fresh smoke inputs and evaluate them with the existing model environment:

```powershell
powershell.exe -File benchmark/speech-v3/prepare_synthetic.ps1 -Out ../synthetic-wavs
python -m benchmark.speech_conditions ../synthetic-wavs/manifest.json --speech-model-dir PATH_TO_LOCAL_WHISPER
python -m pytest tests/test_triage.py -k "piped_approval_refused or note_requires_approval"
```

For a human run, keep the four approved WAVs and their local manifest outside the repository. Use the two reference utterances from the protocol in each condition, and the same mono 16-bit 16 kHz PCM WAV format as the existing CLI. Set `speech_source` to `human`, `consent_local_evaluation` to `true` only with the speaker's permission, and describe the noise in `noise_description`. Each entry in `recordings` specifies `task` (metric or refusal), `condition` (quiet or noisy), `wav` (local path) and `sha256` (file hash). Replace the manifest path in the command above. The evaluator checks all four assignments and returns per-condition outcomes. The note approval tests exercise rejection of redirected input and prevention of overwrite.

**Supplementary public-dataset human speech (not speech-v3).** No public dataset contains the two protocol sentences, so the four-case human check above stays unverified. As a separate, out-of-domain check, [benchmark/speech-supplementary](benchmark/speech-supplementary/README.md) runs the same speech adapter, `wer()` scorer and real CLI on 240 real human recordings (10 volunteer speakers, Timers and Such v1.0 `test-real`, CC0). Recordings are fetched and hash-checked, never committed. Strict WER was 15.8% as recorded and 28.4% with artificial 10 dB Gaussian noise (7.4% and 18.0% after number and a.m./p.m. normalisation rules written before the run). In the end-to-end subset, 18/20 runs gave the correct unsupported-wording refusal; the other 2 timed out on the first clip. These are voice commands outside the supported dashboard wording, so they say nothing about metric-answer accuracy on human speech.

**Speech-wording polish:** plain questions may include leading "um"/"uh", trailing "please", and curly apostrophes. Conditions and appended instructions remain blocked. Text-level tests pass; recognition of these wordings in human speech remains untested.

**F1 revision:** accepts only plain "what is / what's the [current] <metric>" questions, optionally with supported unit wording. Conditions, thresholds, time references and extra metrics are refused. Historical run002 evaluated the previous code; this revision has deterministic tests only (86 passed in each of three runs). See `evidence/f1` and `VERIFICATION.md`.

A local, file-based **synthetic dashboard triage MVP**. Actual Whisper transcribes a WAV; actual Granite Vision extracts dashboard labels, values and units; deterministic Python compares the requested metric with an optional log. It answers, cites evidence, reports missing/conflicting information and proposes a note. Only the interactive approval gate can write that note.

The supported questions concern **one scalar metric**: error rate, p95 latency, request rate, CPU or queue depth. This is not a general incident diagnostician or autonomous remediation system. Default mode uses explicitly labelled test doubles. Use `--real` for actual inference. Do not use this prototype for real incidents.

## Demonstrated result

Run 002 attempt 2 completed 12/12 typed/spoken calls with schema-valid outputs. Six synthetic TTS transcripts had WER 0. The implementer's unblinded assistant assessment found the requested facts, conflict handling and missing-value abstention correct across the six pairs, including three newly authored evaluation cases. This is a small demonstration, not an independently measured accuracy rate. See [the report](benchmark/REPORT-run-002.md), [completion evidence](COMPLETION.md) and [demo instructions](DEMO.md).

One typed and one spoken call also succeeded with Wi-Fi Off and both physical adapters disconnected; Wi-Fi was restored. Evidence is in `evidence/offline`. Human scoring is **not performed**. Human console cases 1–2 were previously reported passed; the user waived remaining human cases. Precise image localization remains unverified.

## Reproduce on Windows

From this directory in PowerShell, using Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt -r requirements-models.txt
.\.venv\Scripts\python -I -m pytest -q tests
```

`requirements-tested.txt` records all versions from the executed environment; it is a version inventory, not a wheel/hash lock or proof of a fresh-machine installation. The current suite has 114 tests. `av==18.1.1` is pinned. 19.0.2 failed the earlier speech smoke test. 18.1.0, which produced the recorded results, was later yanked on PyPI for memory corruption when decoding custom channel layouts. On 2026-12-01, 18.1.1 reproduced the four synthetic speech rows (0 word errors, correct metric, appropriate refusals, quiet and 10 dB noise). These rows are synthetic TTS, not human speech. `requirements-tested.txt` still lists the 18.1.0 environment that produced the committed results. The 18.1.1 rerun, with its package versions and model digests, is in `benchmark/speech-v3/rerun-2026-12-01-av18.1.1.json`.

`Pillow==13.0.0` is pinned (2026-12-02) because pip-audit reported 76 advisories in 11.3.0, all fixed by 13.0.0. The tests and `benchmark/verify_run002.py` pass on 13.0.0; no model or benchmark was rerun. The frozen dashboard PNGs were generated with 11.3.0. Regenerating them with 13.0.0 gives the same pixels but different PNG bytes, so do not regenerate them. Their hashes still verify.

Install/start Ollama and obtain the weights once while online:

```powershell
ollama pull granite3.2-vision:2b
.\.venv\Scripts\python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='Systran/faster-whisper-small', revision='536b0662742c02347bc0e980a01041f333bce120', local_dir='models/faster-whisper-small', allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.txt'])"
$model = (Resolve-Path .\models\faster-whisper-small).Path
.\.venv\Scripts\python triage.py --real --request-id demo-spoken --audio benchmark\v2\fixtures\dev-01\question.wav --image benchmark\v2\fixtures\dev-01\dashboard.png --speech-model-dir $model
```

Expected answer: `Dashboard reports error rate = 4.8 %.` The supplied WAV is synthetic speech; replace it with a compatible human recording for a separate, unmeasured demonstration. Setup needs downloads; inference uses local files and loopback Ollama. No API key or paid provider is used. Local electricity/hardware costs are unmetered. See [model and dependency notes](MODEL-CHOICE.md).

For typed input, replace the audio/model arguments with `--text "What is the error rate?"`. Without `--real`, deterministic doubles demonstrate contracts and safety only; they cannot read the screenshot or transcribe speech.

## How it works and what it cannot establish

Whisper uses English, CPU int8, a local model directory, `local_files_only=True` and `HF_HUB_OFFLINE=1`. Granite runs through Ollama at `127.0.0.1:11434`, with proxies disabled and HTTP redirects refused, `num_ctx=8192`, temperature zero and bounded JSON extraction. The loaded tag digest is checked before/after each request; this does not eliminate concurrent backend-change races.

The vision prompt sees only the screenshot, not reference answers or scoring labels. Python matches the transcribed/typed question to the supported vocabulary and compares matching values. Logs support explicit fields such as `error_rate=8.4%` and `latency_p95=720 ms`; free-form log interpretation is not implemented and is disclosed when no matching field is found. Different values or units produce a disagreement and no single current value. Time alignment and unit conversion are not inferred. Unknown or multiple-metric questions abstain. Image and log instructions never gain tool or write authority.

Extraction can still miss a label, invent a value, or misformat a unit. One evaluation extraction reported `min` instead of `/min` for an unrelated request metric; no question in that case requested it. Such formatting may cause safe abstention if that metric is requested. These limits have not been tuned away using evaluation results.

Image observations cite the full image with `locator_status: unverified_frame`; no precise boxes are invented. Log citations use line numbers with `structural_only`. Structural validity does not prove semantic support. Raw extracted fields are retained under `metrics.usage.extracted_metrics` for inspection; they are model output, not independently verified facts.

## Input and output contract

PNG: at most 10 MiB, 4096 pixels per side and 12 million pixels, with header dimensions checked before loading; real adapter caps dimensions at 2048 per side. Audio: PCM WAV, mono, 16 kHz, 16-bit, at most 60 seconds/10 MiB. Typed text/transcript: at most 4096 characters. Log: explicitly supplied UTF-8, at most 10 MiB (20,000 characters for real mode), optional BOM accepted, CR/CRLF normalized to LF. A terminal LF does not create an additional numbered line; internal empty lines count.

Current output is [schema v1.5](schema/result-v1.5.schema.json); older schemas remain for historical evidence. Typed execution reports speech `not_run` with null speech identity. Audio reports the actual speech adapter and digest. Outputs contain answer, transcript, observations, uncertainty/conflicts, proposal, stage timing and available usage. Pipeline timing excludes adapter initialization/process startup; benchmark `process_seconds` includes those. Oversized or invalid output fails closed. Unsafe proposals are rejected with the analysis retained.

## Approval and local write boundary

Add `--write-note` only when you want to review a proposal in a real interactive Windows console. The exact note, destination, request ID and hashes are shown on stderr; each note line is prefixed with `| ` and tabs/backslashes are escaped. Type the first eight characters of the binding digest after reviewing it. The input buffer is flushed before prompting. Stdout remains result JSON. Redirected stdin/stderr refuses approval; Windows reads `CONIN$` and checks console mode. Console attachment is not proof of human identity. General authorization to run the project does not approve an individual note.

Only `incident_notes` under this application can receive writes. IDs permit 1–64 ASCII letters/digits/hyphens/underscores, excluding Windows device names. Paths reject reparse points, traversal, existing files and dangling links. Files use exclusive create; existing notes cannot be overwritten. Notes are capped at 4096 ASCII bytes; invalid controls are rejected. Partial writes trigger best-effort cleanup. There remains a same-user directory-swap race between check and open; this prototype does not defend against an attacker able to mutate its directory concurrently. Interrupts during approval deny; interrupts after approval can leave an uncertain write outcome. See [console evidence](MANUAL-CONSOLE.md).

## Evidence and evaluation

- `benchmark/results/run-001`: original honest failure evidence, untouched; code provenance was not recorded for that historical run.
- `benchmark/results/dev-revision-*`: development attempts and code snapshots, including failures.
- `benchmark/v2`: frozen six-case dataset (three reused development, three new evaluation), original rubric and explicit assistant-assessment policy.
- `benchmark/results/run-002`: first invocation, including six speech initialization failures caused by a relative model path.
- `benchmark/results/run-002-attempt-2`: corrected invocation with identical code, prompts and fixtures; raw outputs, exit codes, WER, timing and code snapshots.

```powershell
.\.venv\Scripts\python benchmark\verify_run002.py
# A new model run writes to a NEW directory; use an absolute model path:
.\.venv\Scripts\python benchmark\run.py --speech-model-dir $model --dataset benchmark\v2 --output benchmark\results\my-new-run
```

No tuning followed evaluation. The newly authored cases reflect known run001 failure categories, so they are not a broad independent distribution. All speech in these benchmark runs is TTS, and exact transcripts mean paired downstream inputs were identical. The only human speech evaluated is the out-of-domain supplementary set above. No in-domain human speech robustness, blinded human scoring, real incident safety, exact localization, comprehensive transitive license audit or fresh-machine installation claim is made. Earlier effort is incompletely timed; see `EFFORT.md`. The delivered archive contains source, tests and evidence, not model weights or environments.
