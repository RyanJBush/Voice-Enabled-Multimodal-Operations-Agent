"""SUPPLEMENTARY human-speech ASR benchmark for the Voice Ops project.

This is NOT the speech-v3 four-case acceptance check. It does not use the protocol sentences,
does not claim speaker consent from this user, and never writes a speech-v3 manifest.

Speech: Timers and Such v1.0 `test-real` split (240 clips, 10 volunteer speakers, CC0 1.0),
real human recordings made on the speakers' own computers. The synthetic (TTS) splits are excluded.

Conditions:
  as-recorded          the real human clip, unchanged
  added-gaussian-10db  ARTIFICIAL: the same clip plus zero-mean Gaussian noise at 10 dB RMS SNR,
                       saturated to int16, random.Random(223) per clip, i.e. the speech-v3
                       `synthetic_noise` recipe (benchmark/speech-v3/add_noise.py)

ASR: the project's own adapter (speech_adapter.py LocalSpeech: faster-whisper, CPU int8,
language=en, beam_size=5). Scoring: the project's own wer() from benchmark/run.py.

    python benchmark/speech-supplementary/run_asr.py --data-dir DATA --whisper-dir DIR --out NEW_DIR
"""
import argparse
import ast
import csv
import hashlib
import io
import json
import math
import random
import re
import struct
import sys
import time
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = None  # set from --data-dir (the folder made by fetch_data.py)
SOURCE = {
    "dataset": "Timers and Such v1.0",
    "split": "test-real (real human speech only; train/dev/test-synth TTS splits excluded)",
    "doi": "10.5281/zenodo.4623772",
    "archive": "https://zenodo.org/records/4623772/files/timers-and-such-v1.0.zip",
    "archive_md5_per_zenodo": "23e819241f46dbc71d09a84c2ad5d527",
    "licence": "CC0 1.0 Universal (LICENSE file inside the archive; paper arXiv:2104.01604 states CC0)",
    "collection": "volunteers read randomly generated prompts on their own computers; per-speaker IDs are anonymous UUIDs",
    "retrieval": "individual archive members fetched by HTTP range request; each member's zip CRC-32 and size verified",
    "citation": "Lugosch, Papreja, Ravanelli, Heba, Parcollet. Timers and Such: A Practical Benchmark for Spoken Language Understanding with Numbers. NeurIPS 2021 Datasets and Benchmarks.",
}

# --- secondary text normaliser (fixed before any run; strict WER uses raw text) ---------------
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
FRACTIONS = {"1/2": "one half", "1/3": "one third", "2/3": "two thirds", "1/4": "one quarter", "3/4": "three quarters"}


def int_words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + int_words(n % 100))
    if n < 1_000_000:
        return int_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + int_words(n % 1000))
    return " ".join(ONES[int(d)] for d in str(n))


def num_words(token):
    whole, _, frac = token.partition(".")
    out = int_words(int(whole)) if whole else "zero"
    if frac:
        out += " point " + " ".join(ONES[int(d)] for d in frac)
    return out


def normalise(text):
    t = text.lower().replace("’", "'")
    for k, v in FRACTIONS.items():
        t = t.replace(k, v)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)
    t = re.sub(r"\b(\d{1,2}):00\b", r"\1", t)
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b", r"\1 \2", t)
    t = re.sub(r"\b([ap])\.?\s?m\b\.?", r" \1m ", t)
    t = re.sub(r"(\d)(am|pm)\b", r"\1 \2", t)
    t = t.replace("what's", "what is").replace("-", " ")
    t = re.sub(r"\d+(?:\.\d+)?", lambda m: " " + num_words(m.group(0)) + " ", t)
    words = re.findall(r"[a-z0-9]+", t)
    return " ".join(w for w in words if w != "and")


# --- artificial noise: speech-v3 synthetic_noise recipe --------------------------------------
def add_gaussian(pcm, snr_db=10.0, seed=223):
    samples = [v for (v,) in struct.iter_unpack("<h", pcm)]
    sigma = math.sqrt(sum(s * s for s in samples) / len(samples)) / math.sqrt(10 ** (snr_db / 10))
    rng = random.Random(seed)
    mixed = [max(-32768, min(32767, round(s + rng.gauss(0, sigma)))) for s in samples]
    return struct.pack(f"<{len(mixed)}h", *mixed)


def wav_bytes(pcm):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return buf.getvalue()


def corpus(rows, key, ref_field):
    pairs = [(r[ref_field], r[key]) for r in rows if r.get(key) is not None]
    words = sum(len(re.findall(r"[a-z0-9]+", ref.lower())) for ref, _ in pairs)
    errors = sum(round(WER(ref, hyp) * len(re.findall(r"[a-z0-9]+", ref.lower()))) for ref, hyp in pairs)
    exact = sum(WER(ref, hyp) == 0 for ref, hyp in pairs)
    return {"utterances": len(pairs), "reference_words": words, "word_errors": errors,
            "wer": round(errors / words, 4) if words else None, "exact_match_utterances": exact}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, type=Path, help="folder written by fetch_data.py")
    ap.add_argument("--whisper-dir", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path, help="new results directory")
    ap.add_argument("--limit", type=int, default=0, help="first N clips only (smoke test)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)

    sys.path.insert(0, str(REPO))
    global WER, DATA
    DATA = args.data_dir.resolve()
    from benchmark.run import wer as WER  # the project's scorer, unchanged
    from speech_adapter import LocalSpeech  # the project's ASR adapter, unchanged

    rows = list(csv.DictReader(open(DATA / "test-real.csv", encoding="utf-8")))
    rows.sort(key=lambda r: r["path"])
    if args.limit:
        rows = rows[: args.limit]
    asr = LocalSpeech(str(args.whisper_dir))
    results, t0 = [], time.time()
    for i, r in enumerate(rows, 1):
        wav_path = DATA / Path(r["path"])
        raw = wav_path.read_bytes()
        with wave.open(io.BytesIO(raw)) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000), r["path"]
            pcm = w.readframes(w.getnframes())
        noisy = wav_bytes(add_gaussian(pcm))
        hyp_clean = asr.transcribe(raw)
        hyp_noisy = asr.transcribe(noisy)
        ref = r["transcription"]
        results.append({
            "path": r["path"], "sha256": hashlib.sha256(raw).hexdigest(), "speaker": r["speakerId"],
            "intent": ast.literal_eval(r["semantics"])["intent"], "seconds": round(len(pcm) / 32000, 2),
            "reference": ref, "reference_norm": normalise(ref),
            "hyp_as_recorded": hyp_clean, "hyp_added_gaussian_10db": hyp_noisy,
            "hyp_as_recorded_norm": normalise(hyp_clean), "hyp_added_gaussian_10db_norm": normalise(hyp_noisy),
            "dataset_asr_hyp_norm": normalise(r["asr_transcription"]),
        })
        if i % 20 == 0:
            print(f"{i}/{len(rows)} clips, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)

    for x in results:
        x["wer_strict_as_recorded"] = WER(x["reference"], x["hyp_as_recorded"])
        x["wer_strict_added_gaussian_10db"] = WER(x["reference"], x["hyp_added_gaussian_10db"])
        x["wer_norm_as_recorded"] = WER(x["reference_norm"], x["hyp_as_recorded_norm"])
        x["wer_norm_added_gaussian_10db"] = WER(x["reference_norm"], x["hyp_added_gaussian_10db_norm"])
        # transcript audit: two independent ASR systems agree with each other but not with the prompt
        x["audit_flag"] = (x["hyp_as_recorded_norm"] == x["dataset_asr_hyp_norm"] != x["reference_norm"])

    summary = {
        "strict_as_recorded": corpus(results, "hyp_as_recorded", "reference"),
        "strict_added_gaussian_10db": corpus(results, "hyp_added_gaussian_10db", "reference"),
        "normalised_as_recorded": corpus(results, "hyp_as_recorded_norm", "reference_norm"),
        "normalised_added_gaussian_10db": corpus(results, "hyp_added_gaussian_10db_norm", "reference_norm"),
        "dataset_baseline_asr_normalised": corpus(results, "dataset_asr_hyp_norm", "reference_norm"),
        "by_intent_normalised": {}, "by_speaker_normalised": {},
        "transcript_audit_flags": sum(x["audit_flag"] for x in results),
    }
    for field, bucket in (("intent", "by_intent_normalised"), ("speaker", "by_speaker_normalised")):
        for value in sorted({x[field] for x in results}):
            sub = [x for x in results if x[field] == value]
            summary[bucket][value] = {
                "as_recorded": corpus(sub, "hyp_as_recorded_norm", "reference_norm")["wer"],
                "added_gaussian_10db": corpus(sub, "hyp_added_gaussian_10db_norm", "reference_norm")["wer"],
                "utterances": len(sub)}

    report = {
        "benchmark": "SUPPLEMENTARY public-dataset human-speech ASR benchmark (not the speech-v3 four-case acceptance)",
        "speech_source": "human (public dataset; consent handled by the dataset creators, not by this user)",
        "conditions": {
            "as_recorded": "real human recording, unchanged (uncontrolled home/office conditions, not labelled quiet or noisy by the dataset)",
            "added_gaussian_10db": "ARTIFICIAL noise: zero-mean Gaussian, 10 dB RMS SNR, int16 saturation, random.Random(223) per clip (speech-v3 synthetic_noise recipe)"},
        "source": SOURCE,
        "asr": {"adapter": "speech_adapter.py LocalSpeech", "model_digest": asr.digest,
                "settings": "faster-whisper, device=cpu, compute_type=int8, language=en, beam_size=5"},
        "scoring": {"strict": "benchmark/run.py wer() on raw reference vs raw hypothesis",
                    "normalised": "same wer() after normalise(): lowercase, digits->words, what's->what is, a.m./p.m.->am/pm, hyphens->spaces, drop 'and'"},
        "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), REPO / "speech_adapter.py", REPO / "benchmark" / "run.py")},
        "elapsed_seconds": round(time.time() - t0, 1),
        "summary": summary,
        "results": results,
    }
    (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
