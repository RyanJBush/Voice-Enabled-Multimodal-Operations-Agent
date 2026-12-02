import json
from pathlib import Path

import pytest

from benchmark.speech_conditions import evaluate


def test_human_manifest_requires_consent_before_opening_audio(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"speech_source":"human", "consent_local_evaluation":False}))
    with pytest.raises(ValueError, match="consent"):
        evaluate(manifest, Path("unused"))


def test_result_rows_record_input_wav_and_hash(tmp_path, monkeypatch):
    import hashlib
    import subprocess
    rows = []
    for task in ("metric", "refusal"):
        for condition in ("quiet", "noisy"):
            wav = tmp_path / f"{task}-{condition}.wav"
            wav.write_bytes(f"{task}-{condition}".encode())
            rows.append({"task": task, "condition": condition, "wav": wav.name,
                         "sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"speech_source": "synthetic", "noise_description": "test",
                                    "recordings": rows}))

    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="triage", timeout=1)

    monkeypatch.setattr("benchmark.speech_conditions.subprocess.run", fake_run)
    report = evaluate(manifest, tmp_path)
    assert [(r["wav"], r["sha256"]) for r in report["results"]] == [(r["wav"], r["sha256"]) for r in rows]


def test_unpaired_recordings_rejected(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"speech_source":"synthetic", "noise_description":"test", "recordings":[]}))
    with pytest.raises(ValueError, match="quiet and one noisy"):
        evaluate(manifest, Path("unused"))
