"""SUPPLEMENTARY end-to-end check: real human voice commands through the normal real CLI.

Not the speech-v3 four-case acceptance. Every Timers and Such command (timers, alarms, maths,
unit conversion) is outside the Voice agent's supported dashboard wording, so the correct product
behaviour is the unsupported-wording refusal. This mirrors benchmark/speech_conditions.py:
same triage.py --real command, same dashboard fixture, same refusal-prefix rule, notes never requested.

Subset (fixed before running): the first clip, by file path, of each of the 10 test-real speakers,
in two conditions: as-recorded (real) and added-gaussian-10db (ARTIFICIAL, speech-v3 recipe).

    python benchmark/speech-supplementary/run_agent_subset.py --data-dir DATA --whisper-dir DIR --out NEW_DIR
"""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # allow `python -I` and running from any folder
from run_asr import REPO, SOURCE, add_gaussian, wav_bytes

PROTOCOL = json.loads((REPO / "benchmark" / "speech-v3" / "protocol.json").read_bytes())
PREFIX = PROTOCOL["cases"]["refusal"]["expected_refusal_prefix"]


def select_subset(rows):
    """First clip, by file path, of each speaker; uses only the CSV, never model output."""
    first = {}
    for r in sorted(rows, key=lambda r: r["path"]):
        first.setdefault(r["speakerId"], r)
    return list(first.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, type=Path, help="folder written by fetch_data.py")
    ap.add_argument("--whisper-dir", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--python", default=sys.executable, help="interpreter for triage.py (the kit venv)")
    args = ap.parse_args()
    wavs = args.out / "wavs"
    wavs.mkdir(parents=True, exist_ok=False)

    DATA = args.data_dir.resolve()
    rows = list(csv.DictReader(open(DATA / "test-real.csv", encoding="utf-8")))
    results = []
    for n, r in enumerate(select_subset(rows), 1):
        raw = (DATA / Path(r["path"])).read_bytes()
        with wave.open(io.BytesIO(raw)) as w:
            pcm = w.readframes(w.getnframes())
        for condition, data in (("as_recorded", raw), ("added_gaussian_10db", wav_bytes(add_gaussian(pcm)))):
            wav = wavs / f"s{n:02d}-{condition}.wav"
            wav.write_bytes(data)
            cmd = [args.python, str(REPO / "triage.py"), "--real", "--request-id", f"supp-s{n:02d}-{condition}",
                   "--audio", str(wav.resolve()), "--image", str(REPO / PROTOCOL["dashboard"]),
                   "--speech-model-dir", str(args.whisper_dir.resolve())]
            res = {"speaker_index": n, "source_path": r["path"], "condition": condition,
                   "sha256": hashlib.sha256(data).hexdigest(), "reference": r["transcription"],
                   "completed": False, "appropriate_refusal": False}
            try:
                proc = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=300, cwd=str(REPO))
                body = json.loads(proc.stdout)
                res["exit_code"] = proc.returncode
                res["status"] = body.get("status")
                if proc.returncode == 0 and body["status"] == "ok":
                    ok_state = body["note_action"] == "not_requested" and body["transcription"]["status"] == "completed"
                    res.update(completed=ok_state, transcript=body["transcription"]["text"], answer=body["answer"],
                               appropriate_refusal=ok_state and body["answer"].startswith(PREFIX))
            except (subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
                res["error"] = type(exc).__name__
            results.append(res)
            print(f"{res['speaker_index']:02d} {condition:20s} completed={res['completed']} refusal={res['appropriate_refusal']}", flush=True)

    report = {
        "benchmark": "SUPPLEMENTARY end-to-end refusal check on public-dataset human speech (not the speech-v3 four-case acceptance)",
        "source": SOURCE, "expected": "unsupported-wording refusal for every clip",
        "refusal_prefix": PREFIX, "dashboard": PROTOCOL["dashboard"],
        "conditions": {"as_recorded": "real human recording, unchanged",
                       "added_gaussian_10db": "ARTIFICIAL Gaussian noise, 10 dB, seed 223 (speech-v3 synthetic_noise recipe)"},
        "summary": {c: {"runs": sum(x["condition"] == c for x in results),
                        "completed": sum(x["completed"] for x in results if x["condition"] == c),
                        "appropriate_refusal": sum(x["appropriate_refusal"] for x in results if x["condition"] == c)}
                    for c in ("as_recorded", "added_gaussian_10db")},
        "results": results,
    }
    (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
