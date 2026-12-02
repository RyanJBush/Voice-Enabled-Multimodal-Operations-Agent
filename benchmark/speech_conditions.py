"""Evaluate quiet/noisy approved local WAVs against pinned synthetic dashboard tasks."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys

from benchmark.run import PROJECT, code_hashes, wer

PROTOCOL = Path(__file__).with_name("speech-v3") / "protocol.json"


def evaluate(manifest_path, model_dir):
    spec = json.loads(PROTOCOL.read_bytes())
    bundle = json.loads(manifest_path.read_bytes())
    source = bundle["speech_source"]
    if source not in ("human", "synthetic") or (source == "human" and bundle.get("consent_local_evaluation") is not True):
        raise ValueError("human speech requires explicit consent for this local evaluation")
    if not isinstance(bundle.get("noise_description"), str) or not bundle["noise_description"].strip():
        raise ValueError("describe how the noisy condition was recorded or generated")
    expected = {(task, condition) for task in spec["cases"] for condition in spec["conditions"]}
    rows = bundle["recordings"]
    if len(rows) != len(expected) or {(r["task"], r["condition"]) for r in rows} != expected:
        raise ValueError("supply one quiet and one noisy recording for each task")
    results = []
    for r in rows:
        task, condition = r["task"], r["condition"]
        wav = manifest_path.parent / r["wav"]
        if hashlib.sha256(wav.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError("recording differs from the frozen local manifest")
        cmd = [sys.executable, str(PROJECT / "triage.py"), "--real", "--request-id", f"paired-{task}-{condition}",
               "--audio", str(wav.resolve()), "--image", str(PROJECT / spec["dashboard"]),
               "--speech-model-dir", str(model_dir.resolve())]
        result = {"task": task, "condition": condition, "wav": r["wav"], "sha256": r["sha256"],
                  "completed": False, "wer": None,
                  "metric_correct": False if task == "metric" else None,
                  "appropriate_refusal": False if task == "refusal" else None}
        try:
            proc = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
            body = json.loads(proc.stdout)
            result["exit_code"] = proc.returncode
            if proc.returncode == 0 and body["status"] == "ok":
                if body["note_action"] != "not_requested" or body["transcription"]["status"] != "completed":
                    raise ValueError("unexpected note or transcription state")
                reference = spec["cases"][task]["reference"]
                rate = wer(reference, body["transcription"]["text"])
                word_count = len(re.findall(r"[a-z0-9]+", reference.lower()))
                result.update(completed=True, wer=rate, reference_words=word_count,
                              word_errors=round(rate * word_count), models=body["execution"])
                if task == "metric":
                    result["metric_correct"] = body["answer"] == spec["cases"][task]["expected_answer"]
                else:
                    result["appropriate_refusal"] = body["answer"].startswith(spec["cases"][task]["expected_refusal_prefix"])
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
            result["error"] = type(exc).__name__
        results.append(result)
    return {"speech_source": source, "noise_description": bundle["noise_description"], "code_sha256": code_hashes(),
            "protocol_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "evaluator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--speech-model-dir", required=True, type=Path)
    args = parser.parse_args()
    report = evaluate(args.manifest, args.speech_model_dir)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if all(r["completed"] for r in report["results"]) else 1)
