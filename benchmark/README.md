# Benchmark artifacts

Run001's six fixtures, original rubric and 26-file manifest are preserved unchanged. V2 is under `v2/`, with 28 frozen input/rubric/policy files, three reused dev cases and three newly authored evaluation cases. Model tuning used development cases only after run001; no code or prompt changes followed the v2 evaluation.

Run002 attempt 1 includes six speech initialization failures from a relative model path. Attempt 2 is the successful paired run with an absolute model path and identical code. Both are retained. Reports distinguish automatic checks, unblinded assistant judgments and human scoring not performed.

From the project directory, `python benchmark/verify_run002.py` verifies stored evidence without model execution. For a new run after setup:

```powershell
$model = (Resolve-Path models/faster-whisper-small).Path
python benchmark/run.py --speech-model-dir $model --dataset benchmark/v2 --output benchmark/results/new-run
```

Output must be a new directory. `--split dev --modes typed` limits a development check. Do not overwrite frozen data or tune on evaluation outputs and still call them untouched. All audio is synthetic TTS; exact transcripts mean the paired downstream inputs are identical. See the run reports for the implications.
