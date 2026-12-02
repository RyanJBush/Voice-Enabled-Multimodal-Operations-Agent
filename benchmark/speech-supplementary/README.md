# Supplementary human-speech benchmark (public dataset)

**Scope.** This is a supplementary benchmark. It is **not** the speech-v3 protocol and does not satisfy it. speech-v3 needs its two domain sentences ("What is the p95 latency in milliseconds?" and "Restart the database server.") spoken by a consenting person in quiet and noisy conditions, and that check is still **unverified**. No public dataset contains those sentences. What this benchmark adds: the project's own speech adapter, scorer and real CLI, run on **real human recordings** of out-of-domain voice commands.

Nothing here writes a speech-v3 manifest or sets `consent_local_evaluation`. The recordings are not committed. `fetch_data.py` downloads them and checks every file against `inputs.sha256`.

## Results (2026-12-02, faster-whisper-small CPU int8, Windows 11)

### Transcription: 240 clips, 10 speakers, 1,529 reference words

| Condition | Strict WER (project `wer()`, raw text) | Normalised WER (rules fixed before scoring) | Utterances with 0 errors (normalised) |
|---|---|---|---|
| As recorded (real) | **15.8%** (241/1,529) | **7.4%** (141/1,899) | 159/240 |
| + Gaussian noise 10 dB (**artificial**) | **28.4%** (434/1,529) | **18.0%** (342/1,899) | 116/240 |
| Dataset authors' own ASR, as recorded (reference point) | n/a | 17.7% (337/1,899) | 122/240 |

- **Strict WER is mostly formatting.** References write "7PM"; Whisper writes "7 p.m.". The normaliser, written into the harness before the run (the author's record; not independently timestamped), maps digits to words, "what's" to "what is", and a.m./p.m. to am/pm. It also drops "and", which counts number words in the reference: 1,899 instead of 1,529.
- **Post-hoc sensitivity** (`posthoc_normalisation.py`; added after the results were seen, and it does not replace the figures above): two more rules fix scoring artefacts. Whisper writes clock times as "4.22 p.m.", and references write negative numbers as "-49". With them, WER is 5.3% as recorded and 16.0% with artificial noise. SetAlarm accounts for most of the change (20.9% → 8.4%).

Per speaker, normalised WER (as recorded / + artificial noise; 24 clips each):

| Speaker | As recorded | + noise 10 dB |
|---|---|---|
| 081b092d | 6.6% | 17.6% |
| 0e52a9e6 | 5.2% | 6.8% |
| 0ed57c65 | 5.2% | 13.9% |
| 18625695 | **21.9%** | **55.6%** |
| 1c8b41bb | 6.2% | 6.2% |
| 1d289ec0 | 6.3% | 15.2% |
| 1fa518f6 | 4.7% | 15.2% |
| 26121c5d | 4.2% | 4.7% |
| 2f4450bc | 5.5% | 13.1% |
| 3119baff | 8.8% | 32.5% |

Per intent, normalised (as recorded / noise): SetAlarm 20.9% / 38.0%, SetTimer 5.1% / 14.8%, SimpleMath 3.6% / 9.1%, UnitConversion 6.5% / 18.6%.

Failure examples, as recorded (reference → Whisper):

| Kind | Reference | Whisper output |
|---|---|---|
| Hallucination | set my alarm for 7AM | Sit with all of them and we'll see you again. |
| Mis-heard words | what is -36 degrees Celsius in Kelvin | What is my statistics degree Celsius in Kelvin? |
| Number segmentation | what's 852 times 928 | What's 8.52 times 9.28? |
| Number segmentation | start timer for 1 hour and 5 minutes | Start time over for 105 minutes. |
| Scoring artefact (post-hoc fixed) | set alarm for 4:22PM | Set alarm for 4.22 p.m. |

### End-to-end agent: 20 runs (10 speakers × 2 conditions) through `triage.py --real`

| Condition | Completed | Correct unsupported-wording refusal | Wrong answer |
|---|---|---|---|
| As recorded (real) | 9/10 | **9/10** | 0 |
| + Gaussian noise 10 dB (artificial) | 9/10 | **9/10** | 0 |
| Total | 18/20 | **18/20 (90%)** | 0 |

- **The two failures are timeouts, both from speaker 1**, which was the first clip of the run, started right after the ASR run ended. Both calls ended in `TimeoutExpired` (300 s limit) and count as failures in the totals above.
- **Diagnostic re-run (not scored):** run once more with the same WAV bytes after the model was loaded, both calls finished in about 4 s with the correct refusal (`results/agent-2026-12-02-diagnostic-s01.json`). This points to a cold-start or model-load stall, not a clip-specific error. That is not proven, because the stall was not instrumented.
- **The refusal held on degraded transcripts.** Every completed run refused, even when the noisy transcript was badly wrong. For example, speaker 10 with noise came out as "I don't think I'm going to be able to read any of these." No run produced a dashboard answer.
- **The run cannot show false refusals.** Every clip in it should be refused, so it tests only that out-of-scope human speech is not answered.

## Dataset provenance and licence

| Item | Value | How verified |
|---|---|---|
| Dataset | Timers and Such v1.0, `test-real` split | Zenodo record [10.5281/zenodo.4623772](https://doi.org/10.5281/zenodo.4623772) |
| Licence | **CC0 1.0 Universal** (public domain dedication) | `LICENSE` inside the archive (SHA-256 `36ffd9dc…`); the paper (arXiv:2104.01604) also says CC0 |
| Speakers | 10 anonymous volunteers (UUID IDs). Ages 20–40; 5 men, 4 women, 1 non-binary; 4 native English speakers, 2 fluent, 4 "somewhat fluent" | `test-demographics.csv` |
| Recording | Volunteers read randomly generated prompts on their own computers. Conditions are uncontrolled and the dataset does not label them quiet or noisy | Paper, section 3 |
| Content | 240 clips (17.0 min, 2.0–7.8 s each): SetTimer 80, UnitConversion 80, SetAlarm 40, SimpleMath 40 | `test-real.csv` |
| Human only | The `*-synth` TTS splits are never fetched | `inputs.sha256` lists only `test-real/` audio |
| Format | Mono 16-bit 16 kHz WAV, as speech-v3 requires; no conversion | WAV header check |
| Consent | Obtained by the dataset creators when they collected the recordings for public release. No consent from this project's user is implied | Paper; CC0 release |

**Reference accuracy.** References are the prompts the speakers read. The dataset creators removed clips that their ASR got 100% or more wrong. The harness flags clips where two independent ASR systems (this Whisper and the dataset's own) agree with each other but not with the prompt. That happened for 21 of 240 clips. Most are small deviations ("set **the** timer" read as "set **a** timer", "an alarm" for "alarm") or sign and decimal formatting ("-49" vs "negative 49", "72.0" vs "72"). Nobody listened to these clips, so the references are not fully verified, and the reported WER may overstate errors by those few words.

**Other datasets considered.** SLURP has real headset and far-field recordings of voice-assistant commands, but its audio is CC BY-NC 4.0 and ships as a single 3.9 GB archive. VOiCES (CC BY 4.0, real noisy rooms) only ships as 20–449 GB archives. Common Voice is behind a terms gate. All TTS splits are excluded.

## Method

- **Conditions:** `as_recorded` is the real clip unchanged. `added_gaussian_10db` is **artificial**: zero-mean Gaussian noise at 10 dB RMS SNR, saturated to int16, `random.Random(223)` per clip. That is the speech-v3 `synthetic_noise` recipe, and a test checks the bytes match `speech-v3/add_noise.py`. It is not a real noisy room.
- **ASR:** `speech_adapter.LocalSpeech`, unchanged: faster-whisper, CPU int8, `language="en"`, `beam_size=5`. The model digest is recorded in the results.
- **Agent subset (rule written into the harness before the run; not independently timestamped):** the first clip by file path of each of the 10 speakers, in both conditions: 20 runs. The rule uses only the CSV, and a test checks it. Every Timers and Such intent (timer, alarm, maths, unit conversion) is outside the supported dashboard wording. So the label for every clip is the product's unsupported-wording refusal, the same prefix speech-v3 uses. Each run is the normal `triage.py --real` with the speech-v3 dashboard fixture and no note request.
- **Primary metric:** strict WER from `benchmark/run.py` `wer()`. The normalised and post-hoc numbers are secondary.

## Runtime and model versions

| Component | Version |
|---|---|
| ASR | Systran faster-whisper-small, local weights; digest `sha256:1066d1af…ed145` (recorded per run) |
| ASR settings | `speech_adapter.LocalSpeech`: CPU, int8, `language="en"`, `beam_size=5` |
| Vision model (agent run) | Ollama 0.40.19, `granite3.2-vision:2b` (ID `3be41a661804`), on the GPU |
| Python packages | Python 3.12.5, faster-whisper 1.2.1, ctranslate2 4.9.1, av 18.1.1, numpy 2.5.5, Pillow 11.3.0 |
| Machine | Windows 11 Home 26100; Intel Core i7-14650HX; NVIDIA RTX 4060 Laptop GPU (used by Ollama only) |
| Wall time | ASR: 1,288 s for 480 transcriptions. Agent: about 28 min, of which about 24 min was the two speaker-1 timeouts |

## Reproduce

Needs Python 3.12, `pip install -r requirements-models.txt`, local faster-whisper-small weights, and Ollama with `granite3.2-vision:2b` (agent run only). Start Ollama and load the model first; a cold start can exceed the 300 s per-call timeout (see the agent results).

```powershell
python benchmark/speech-supplementary/fetch_data.py ..\timers-data
python benchmark/speech-supplementary/run_asr.py --data-dir ..\timers-data --whisper-dir <faster-whisper-small> --out ..\supp-asr
python benchmark/speech-supplementary/run_agent_subset.py --data-dir ..\timers-data --whisper-dir <faster-whisper-small> --out ..\supp-agent
python benchmark/speech-supplementary/posthoc_normalisation.py ..\supp-asr\results.json ..\supp-asr\posthoc.json
python benchmark/speech-supplementary/verify_results.py ..\supp-asr\results.json ..\supp-agent\results.json ..\timers-data
```

The committed results are in `results/`:
- `asr-2026-12-02.json`: per clip, the hash, reference, both hypotheses and all WERs.
- `asr-2026-12-02-posthoc.json`: the post-hoc sensitivity analysis.
- `agent-2026-12-02.json`: per run, the transcript, answer and refusal label.

`asr-2026-12-02.json`, `asr-2026-12-02-posthoc.json` and `agent-2026-12-02.json` are byte-identical to the raw run outputs. `agent-2026-12-02-diagnostic-s01.json` is a hand-assembled summary of the two raw diagnostic outputs, so it is not byte-identical to either. The files contain transcripts and hashes only, no audio. Their `code_sha256` values identify the pre-port scripts that produced them; see "Reproducibility checks" below.

## Reproducibility checks (2026-12-02)

- **Independent recomputation:** `verify_results.py` found 0 problems. It shares no scoring code with the harness and has its own edit-distance code. It re-hashes all 240 inputs against `inputs.sha256`, recomputes every per-clip WER, the corpus totals, and the per-speaker and per-intent figures, and re-derives the 20-run subset and every refusal label.
- **Port equivalence:** the results were produced by pre-port copies of `run_asr.py` and `run_agent_subset.py`. Those copies differ only in how they locate the data and repository folders; their hashes are in `code_sha256`. The committed `run_asr.py` was re-run on the first 24 clips and gave byte-identical transcripts, hashes and WERs in both conditions.
- **Fetch:** `fetch_data.py` re-downloaded deleted files and verified all 243 SHA-256 hashes.
- **Offline tests:** `tests/test_speech_supplementary.py` covers the normalisers, the noise recipe (byte-equal to `speech-v3/add_noise.py`), the subset rule, the zip reader (including CRC rejection), the input manifest, and the internal consistency of the committed results.

## Limitations

- Out-of-domain for the product: no question in this set asks about a dashboard, so it says nothing about metric-answer accuracy on human speech.
- Ten speakers, read prompts, home-computer microphones. The noise condition is artificial Gaussian noise, not a real noisy room.
- References were not checked by listening (see "Reference accuracy").
- The agent subset is small (10 clips × 2 conditions), and every label is "refuse", so it cannot measure false refusals or answer accuracy.
- The two agent timeouts were not instrumented, so the cold-start explanation is an inference from timing and the diagnostic re-run.
- One machine (Windows 11, CPU). GPU and other platforms were not run.
