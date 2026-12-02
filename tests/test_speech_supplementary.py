"""Offline tests for the supplementary public-dataset human-speech benchmark (no audio, no models)."""
import hashlib
import io
import json
import re
import struct
import subprocess
import sys
import wave
import zipfile
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SUPP = ROOT / "benchmark" / "speech-supplementary"
sys.path.insert(0, str(SUPP))

import posthoc_normalisation  # noqa: E402
import remote_zip  # noqa: E402
import run_asr  # noqa: E402
from run_agent_subset import select_subset  # noqa: E402
from benchmark.run import wer  # noqa: E402


@pytest.mark.parametrize("ref, hyp", [
    ("set alarm for 7PM", "Set alarm for 7 p.m."),
    ("convert 587 yards to millimeters", "Convert five hundred and eighty-seven yards to millimeters."),
    ("what's 13.73 minus 55.0", "What is 13.73 minus 55.0?"),
    ("what is two-thirds of 9", "What is 2/3 of 9?"),
    ("set alarm for 11AM", "Set alarm for 11:00 a.m."),
])
def test_preregistered_normaliser_equates_formatting_only(ref, hyp):
    assert run_asr.normalise(ref) == run_asr.normalise(hyp)


def test_preregistered_normaliser_keeps_real_differences():
    assert run_asr.normalise("set a timer for 5 minutes") != run_asr.normalise("set the timer for 5 minutes")
    assert run_asr.normalise("convert 55 quarts") != run_asr.normalise("convert 5 quarts")


def test_posthoc_rules_cover_only_clock_times_and_signs():
    p = posthoc_normalisation.posthoc
    assert p("set alarm for 4:22PM") == p("Set alarm for 4.22 p.m.")
    assert p("set the alarm for 4:00AM") == p("Set the alarm for 4 a.m.")
    assert p("what's -49 degrees") == p("What's negative 49 degrees")
    assert p("calculate 46.9 divided by 72.0") != p("Calculate 46.9 divided by 72.")
    assert p("set alarm for 2:33AM") != p("Set alarm for 233am.")


def _wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def test_artificial_noise_is_the_speech_v3_recipe(tmp_path):
    """Our added_gaussian_10db bytes equal what benchmark/speech-v3/add_noise.py writes."""
    samples = [int(8000 * ((i % 40) - 20) / 20) for i in range(4000)]
    for task in ("metric", "refusal"):
        _wav(tmp_path / f"{task}-quiet.wav", samples)
    subprocess.run([sys.executable, str(ROOT / "benchmark" / "speech-v3" / "add_noise.py"), str(tmp_path)], check=True)
    with wave.open(str(tmp_path / "metric-quiet.wav")) as w:
        pcm = w.readframes(w.getnframes())
    assert run_asr.wav_bytes(run_asr.add_gaussian(pcm)) == (tmp_path / "metric-noisy.wav").read_bytes()


def test_subset_rule_uses_only_paths_and_speakers():
    rows = [{"path": p, "speakerId": s} for p, s in
            [("test-real/b_2.wav", "B"), ("test-real/a_9.wav", "A"), ("test-real/b_1.wav", "B"), ("test-real/a_10.wav", "A")]]
    assert [r["path"] for r in select_subset(rows)] == ["test-real/a_10.wav", "test-real/b_1.wav"]
    assert select_subset(list(reversed(rows))) == select_subset(rows)


def test_remote_zip_reads_members_and_rejects_corruption(tmp_path, monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("LICENSE", b"CC0", compress_type=zipfile.ZIP_STORED)
        z.writestr("test-real/x.wav", b"RIFF" * 500, compress_type=zipfile.ZIP_DEFLATED)
    blob = bytearray(buf.getvalue())
    monkeypatch.setattr(remote_zip, "size", lambda url: len(blob))
    monkeypatch.setattr(remote_zip, "rng", lambda url, a, b: bytes(blob[a:b + 1]))
    entries = remote_zip.central_directory("local")
    assert remote_zip.get("local", entries, "test-real/x.wav") == b"RIFF" * 500
    method, crc, csize, usize, off = entries["LICENSE"]
    start = off + 30 + len("LICENSE")
    blob[start] ^= 0xFF
    with pytest.raises(SystemExit, match="CRC"):
        remote_zip.get("local", entries, "LICENSE")


def test_input_manifest_is_human_split_only():
    lines = (SUPP / "inputs.sha256").read_text().splitlines()
    names = [line.split(" *", 1)[1] for line in lines]
    assert len(names) == 243 and sum(n.endswith(".wav") for n in names) == 240
    assert all(n.startswith("test-real/") for n in names if n.endswith(".wav"))
    assert not any("synth" in n for n in names)


def _committed(name):
    return json.loads((SUPP / "results" / name).read_text(encoding="utf-8"))


def test_committed_asr_results_are_internally_consistent():
    report = _committed("asr-2026-12-02.json")
    manifest = dict(reversed(line.split(" *", 1)) for line in (SUPP / "inputs.sha256").read_text().splitlines())
    assert len(report["results"]) == 240
    for cond, ref_key, hyp_key in (("strict_as_recorded", "reference", "hyp_as_recorded"),
                                   ("normalised_added_gaussian_10db", "reference_norm", "hyp_added_gaussian_10db_norm")):
        errors = words = 0
        for row in report["results"]:
            n = len(re.findall(r"[a-z0-9]+", row[ref_key].lower()))
            errors += round(wer(row[ref_key], row[hyp_key]) * n)
            words += n
        assert (errors, words) == (report["summary"][cond]["word_errors"], report["summary"][cond]["reference_words"])
    assert all(manifest[row["path"]] == row["sha256"] for row in report["results"])
    assert "not the speech-v3" in report["benchmark"]


def test_committed_agent_results_match_the_preset_subset_and_refusal_rule():
    report = _committed("agent-2026-12-02.json")
    asr = _committed("asr-2026-12-02.json")
    subset = select_subset([{"path": r["path"], "speakerId": r["speaker"]} for r in asr["results"]])
    assert [(x["source_path"], x["condition"]) for x in report["results"]] == \
        [(r["path"], c) for r in subset for c in ("as_recorded", "added_gaussian_10db")]
    prefix = json.loads((ROOT / "benchmark" / "speech-v3" / "protocol.json").read_bytes())["cases"]["refusal"]["expected_refusal_prefix"]
    assert report["refusal_prefix"] == prefix
    for x in report["results"]:
        assert x["appropriate_refusal"] == (x["completed"] and x.get("answer", "").startswith(prefix))
