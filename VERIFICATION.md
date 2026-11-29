# Project 15 verification history

## Optional speech-wording polish

The plain-question grammar now allows one leading "um" or "uh" (optional comma), trailing "please" (optional comma), and straight or curly apostrophes in "what's". These are explicit full-string grammar variants, not arbitrary text removal. Conditions, additional metrics and appended instructions still abstain. The refusal now explains the supported wording with an example instead of suggesting that every rejected question has multiple metrics. An unreadable value no longer claims that a format was requested.

Verification: **98 tests passed in 3.76s**, exit0. Added positive speech-text variants and negative variants with thresholds/time conditions/multiple metrics/instructions. This tests text handling, not human speech recognition. No models or new benchmark were run. Historical fixtures, manifests and results were compared byte-for-byte with the F1 ZIP; the stored-run verifier passed and still reports live adapter drift. Run002 remains evidence for its frozen previous code. See evidence/polish.


## F1 follow-up: strict question scope

After Claude accepted the synthetic MVP, F1 tightened keyword matching to whole plain questions: "what is / what's the [current] <supported metric>", optionally with a supported metric-specific unit phrase. Count, threshold, comparison, time-qualified, numeric-condition and multi-metric requests abstain. The digits in the supported p95 label are an explicit exception; arbitrary numbers are not accepted. Unsupported unit conversions abstain. Matching but unparsable values are reported as present but unreadable, not absent.

Run 002 and its 6/6 assistant assessment apply to the **previous code**, not a model evaluation of F1. No model or new benchmark was run. A deterministic replay of all six frozen questions using their recorded extractions produces identical analysis. The live real_adapters.py is now expected to differ from run002; the verifier reports that change and still fails if a stored code snapshot disagrees with its recorded hash. Claude independently accepted the historical results as an assistant assessment, not human scoring. These exact-vocabulary cases do not establish general dashboard understanding.

F1 verification: three full isolated test runs passed: **86 in 3.74s**, **86 in 3.62s**, and **86 passed in 3.57s**. All exit codes were 0. The tests cover conditional questions, unreadable values, all six frozen positive controls and rejection of a corrupted stored snapshot. Fixtures, manifests and historical results were preserved byte-for-byte; evidence is under evidence/f1.


## Final MVP completion, 2026-11-15

Current evidence supersedes historical pending-state descriptions below. See COMPLETION.md and benchmark/REPORT-run-002.md. The implementation now uses actual vision for bounded metric extraction and deterministic comparison/abstention, schema v1.5 (typed speech not_run), aligned log line numbering and no artificial localization uncertainty appended to model output. Final development tests preceded new frozen evaluation.

The deterministic suite passed **63 tests**, exit0. Run002 attempt2 completed **12/12** calls and schema checks, with six TTS WER0 transcripts; assistant assessment (not human scoring) judged all six pairs successful within the narrowed scalar-metric scope. The initial invocation's six spoken initialization failures are preserved. No model/prompt/code changes followed evaluation. Code snapshots, original/v2 fixture manifests and schema hashes verify.

The formerly pending offline repeat is complete: typed and spoken dev01 succeeded with Wi-Fi Off and both physical adapters disconnected; Wi-Fi restored On/Up. Recorded network states, outputs and exit codes are in evidence/offline. This is an observed disconnected-inference test, not a packet-capture audit.

Human scoring remains unperformed; human console cases3�6 remain waived. Exact localization, human speech robustness, fresh-machine setup and comprehensive transitive license audit remain unverified. Historical effort gaps remain. All inputs were synthetic; note approval was not bypassed. Earlier sections below document earlier versions and are retained as history.


## T4: drain fake-server request bodies

Both fake HTTP handlers now read Content-Length bytes before responding, addressing the Windows connection-reset flake reported by Claude. Production code is unchanged. On 2026-11-15, isolated Python pytest runs of the transport test passed **10/10 repetitions** (2 tests each). The full suite passed **3/3 repetitions** (52 tests each), and an additional suite invocation listing the transport test first passed **52 tests**. All these commands exited 0. These repeated passes did not reproduce a separate test-order failure; they do not prove that all possible flakes are eliminated.

With the patched test copied to separate scratch directories, removing ProxyHandler({}) produced **2 failures**, pytest exit 1, because the fake proxy returned {} instead of the expected local response. Removing NoRedirect produced **2 failures**, pytest exit 1, because the expected HTTPError was not raised. Neither mutation failed with a connection-reset error. Copies and captured pytest output are preserved in `../../work/transport-t4-proxy-mutant/mutation-result.txt` and `../../work/transport-t4-redirect-mutant/mutation-result.txt`. Each copy contains real_adapters.py, speech_adapter.py and the transport test; run `python -I -m pytest -q tests/test_local_transport.py` from that copy to reconstruct. This strengthens the earlier T3 evidence, which was collected before the flaky handlers were corrected. Only synthetic local HTTP traffic was used; no models or evaluation data were changed. Offline repeat and human scoring remain pending.

## T3: proxy regression now detects removal of protection

The transport test now sets uppercase/lowercase proxy environment variables before reloading real_adapters, so its module-level opener is rebuilt under the tested environment. BASE is overridden after reload. A default-opener positive control confirms that the synthetic request reaches the local fake proxy; the existing 302/303 redirect controls remain.

Verification on 2026-11-15: `python -I -m pytest -q tests` passed **52 tests in 3.14 seconds**, exit 0. In a scratch copy, removing only `ProxyHandler({})` from the production opener caused **2 transport tests to fail in 2.16 seconds**, pytest exit 1: the fake proxy's empty response replaced the expected local response. The scratch copy and captured output are in `../../work/transport-proxy-mutant-t3` (`mutation-result.txt`); reconstruct by copying real_adapters.py, speech_adapter.py and tests/test_local_transport.py there, replacing `urllib.request.ProxyHandler({}), NoRedirect()` with `NoRedirect()`, and running isolated pytest on that test file. Production adapter code, model prompts, fixtures and run 001 results were unchanged. No models or external network services were used. Offline repeat and human scoring remain pending.

## Privacy-review test hygiene

Fixed the isolated import in test_local_transport.py and explicitly imported urllib.error. The redirect regression now tests both 302 and 303 POST responses, asserts HTTPError with the expected status, and confirms the local leak listener receives nothing. A positive control removes NoRedirect and verifies the same request reaches that listener, preventing a vacuous pass. All payloads are synthetic and listeners are local. Python 3.12 isolated-mode command `python -I -m pytest -q tests` reported **52 passed**, exit 0. No models, benchmark reruns or fixture changes were involved.

## Evaluation review: privacy and provenance fixes

Reproduced proxy routing with synthetic data and a local fake proxy: the new regression failed before the fix. The Ollama transport now uses an explicit empty ProxyHandler and refuses HTTP redirects. The local listener regression passes without receiving a proxy request. Future benchmark runs write hashes of triage.py, real_adapters.py (including the prompt), speech_adapter.py and benchmark/run.py before their first model call, then compare hashes around every call. A regression verifies prompt changes alter provenance hashes. Current suite: **51 passed**, exit 0. Run 001 raw files and frozen fixture manifest were not changed or retroactively given code hashes.

The report now distinguishes Python initialization from Ollama cold loading, warns against paired latency comparisons, and records Claude's proposed 0/6 task-success judgment as assistant-only. Manual console status now correctly records the reported human cases 1–2 and waiver for 3–6.

Remaining: human scoring, network-disabled repeat (Quick Settings may allow a user to disable Wi-Fi without elevation; the earlier lack-of-admin observation did not establish impossibility), low-severity speech-mode/log-line/uncertainty-cap issues, and the main grounding failures. No real incident data is authorized; the project remains scoped to synthetic data. No model tuning or new evaluation was performed in this privacy/provenance revision.

## Benchmark run 001

The user authorized evaluation with the network-disabled repeat pending. All 12 paired runs completed, exited 0 and passed schema validation. All six synthetic TTS transcripts had automated WER 0. The provisional assistant review found four correct answer fields, one partial and one incorrect per mode, with serious conflict/uncertainty defects. This is not human scoring or a task-success estimate. See `benchmark/REPORT-run-001.md`; raw results are preserved. No model, prompt or fixture changes were made based on the evaluation outputs. Human semantic scoring and the offline repeat remain pending.

## Real-adapter smoke check, 2026-11-15

The user waived the human-at-keyboard gate. Faster-whisper 1.2.1 was installed with the pinned local `Systran/faster-whisper-small` revision `536b0662742c02347bc0e980a01041f333bce120` (four downloaded files total 486,212,372 bytes). CPU int8, English, local path and `HF_HUB_OFFLINE=1` transcribed the Windows-generated TTS question exactly in one smoke test. The adapter's SHA-256 over named model files and contents was `1066d1affff5cfb42c5cf85581181f8aa2cbf348fc253ad03dc8a67f40bed145`. First attempt failed exit 1: PyAV 19.0.2 rejected `metadata_errors`; pinning PyAV 18.1.0 fixed that observed decoding failure. This TTS sample is not a human-speech benchmark.

Ollama successfully pulled `granite3.2-vision:2b`, digest `3be41a661804ad72cd08269816c5a145f1df6479ad07e2b3a7e29dba575d2669`, listed size 2.4 GB. Typed and spoken smoke CLI calls each returned exit 0 and read the image's 4.8% error rate correctly, but also repeated irrelevant claims in conflicts/uncertainties and proposed the unhelpful string `None` as a note. The coordinate probe produced incomplete JSON and no box coordinates; no pixel transform was established. The adapter attaches the entire image as an explicitly unverified region rather than inventing precise boxes. Raw synthetic inputs and outputs, timings and available token usage are under `evidence/smoke`. The first unstructured vision attempt failed with invalid source output, exit 1; adding a structured-output schema produced the recorded responses, but did not resolve semantic quality.

Current deterministic suite: 49 passed, exit 0, including frozen-manifest verification and a basic WER check. Both recorded smoke outputs passed schema validation. This is not a semantic grounding test or security audit. A six-scenario rubric and fixtures were frozen at 21:54:25 Eastern with `MANIFEST.sha256` digest `3fbdce5e1f2ef8951b6a7cb4ef7b941b8c80235371dc9d815d0c54cbbc3f6689`; no benchmark run or human scoring has been performed. All scenario audio is synthetic TTS.

The requested repeat with the network adapter disabled was not run. Windows reported this process is not an administrator and the only active physical network adapter is Wi-Fi. The requested sequence puts evaluation after this check, so evaluation is pending. Provider costs, exact memory usage, transitive licence audit, human-speech performance, precise localization and the project-wide effort total remain unverified. The Ollama tag digest is checked before/after each request; that is not a proof against a concurrent tag swap.

On 2026-11-15, the user explicitly waived the remaining human-at-keyboard console gate and authorized continuation on the existing automated evidence. Claude reported human cases 1–2 passed; cases 3–6 were not completed by a human. The waiver is not an additional test result.

## Post-1c refinements

On 2026-11-15, capped transcriptions at 4096 characters and answers at 8192. Unsafe or oversized notes are now omitted and marked rejected while retaining the analysis. The versioned result schema is 1.3. `python -m pytest -q tests` in the existing Python 3.12.5 environment reported **45 passed**, exit 0. The real adapters will need to derive their identities and digests from the loaded artifacts; identity remains self-reported at this deterministic milestone.

The earlier automated Ctrl-C result's exit code 1 was returned by the enclosing PowerShell/pseudoconsole session. The Python process's own exit code was not captured separately, so the two must not be equated. The observed JSON was `denied` and the target file did not exist. A human-at-keyboard console check is still pending. Claude's latest independent report said its own scratch copy passed 42 tests and repeated its automated console checks; that report was relayed by the user, not independently rerun here.

IBM Granite Vision 3.2 2B is the selected candidate for future smoke testing; see `MODEL-CHOICE.md`. No model was downloaded or executed. The earlier Qwen licence conflict remains documented, but Qwen is no longer the selected candidate.

## Milestone 1c review response

On 2026-11-15, changed the speech and vision mode fields independently, copied adapter identity before invocation, added `structural_only` for log locators, tightened source/status schema rules, framed note lines, decoded UTF-8 BOMs, capped typed questions, and limited Ctrl-C denial handling to the approval-read stage. The versioned result schema is now 1.2. The Python 3.12.5 environment ran `python -m pytest -q tests`: **42 passed**, exit 0. This covers mixed real/double labels, identity mutation and invalid identity, BOM, size limit, display framing, schema samples with observations in typed/audio modes and denied/written actions, and runtime rejection of inverted boxes. The schema alone does not compare box coordinates, check image-dependent bounds or prove evidence supports a claim; the runtime checks bounds and ordering. Semantic support remains unevaluated.

An automated Windows pseudoconsole invocation of the CLI waited at the real approval prompt; injected Ctrl-C produced a JSON result with `note_action: denied`, no note file, and the enclosing command reported exit code 1. This was an injected key test, not a human console test. An interrupt after approval is no longer reported as denied; its outcome is uncertain and the destination must be checked. Manual human Ctrl-C verification remains pending.

The user relayed Claude's independent scratch-copy report: 37 tests passed and hidden-console automation exercised approval, rejection, type-ahead flush, Ctrl-Z and stderr redirection. These are Claude-reported automated results, not locally rerun or human-approval evidence. Real adapter work remains gated on the requested manual Ctrl-C check and model choice. Review-round duration was not recorded.

## Milestone 1b review response

On 2026-11-15, Claude's dangling destination link report was reproduced on Windows: the new regression test failed (exit 1) because the outside target was created. After adding a `lexists` destination check, that isolated test passed (exit 0). This rejects a pre-planted dangling link, but does not eliminate a same-user check/open race. The original link test ran in pytest temporary storage.

The existing Python 3.12.5 environment was updated with `jsonschema==4.23.0`; installation exited 0. `python -m pytest -q tests` then reported **37 passed**, exit 0, including the dangling link, schema validation, validated-byte adapter interface, strict observations, partial write cleanup, denied approval, and redirected input. The Pillow limit test now fails if pixel loading precedes the limit check. No real model inference ran. These tests demonstrate the exercised cases, not universal claim support or a security proof.

Interactive `CONIN$`, digest challenge, type-ahead flush, Ctrl-Z and Ctrl-C behavior are **not verified**; the manual procedure is in `MANUAL-CONSOLE.md`. No human approval was simulated. Real adapter work remains blocked on review, model licence selection and the pending genuine console check. The separate `SMOKE-PLAN.md` describes future opt-in model tests.

## Original milestone 1 evidence

On 2026-11-15, a new Python 3.12.5 virtual environment installed `requirements-dev.txt` successfully (exit 0). The clean environment ran `python -m pytest -q tests`: **24 passed**, exit 0, including Windows junction, redirected NUL, piped approval, case-insensitive collision, partial-write cleanup and deterministic failure tests. A typed CLI run against a generated white PNG returned exit 0, labelled deterministic mode, zero observations, explicit uncertainty and no note action. No genuine models were invoked.

These are automated tests, not proof of semantic grounding or a security audit. The actual Windows interactive `CONIN$` approval and display path has not been manually exercised. Race resistance against a same-user attacker changing directory components is not guaranteed; see README threat model. The deterministic adapter does not interpret log conflicts or screenshot instructions: it abstains from all evidence analysis. Evaluation of real unsupported claims, adversarial screenshot content and conflict handling remains pending for genuine adapters. The acceptance criteria requiring a clean install and deterministic tests are met; actual interactive note creation is pending a user-controlled console check.

Pending next milestone: choose a vision model after resolving the licensing question, install and separately verify actual speech and vision adapters, record hardware/latency/model digests and test offline inference, investigate coordinate frames, freeze the six-case benchmark and rubric before evaluation, perform the paired evaluation, and complete transitive licence and effort audits. No evaluation results or real model capability are claimed.

## Completion archive preflight

A clean scratch extraction of the completion package passed **63 tests in 4.38 seconds**, exit0, with isolated Python. The stored-run verifier also exited0 and confirmed 26 original and28 v2 frozen files, 12 original and12 v2 schema-valid outputs, current/code-snapshot hashes, WER and offline results. This is not a fresh-machine dependency installation. Final handoff additions were documentation/evidence only; runtime source is byte-identical to the tested archive and frozen run.
