"""Finish the versioned Windows TTS smoke fixtures using only the standard library."""
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import sys
import wave

root = Path(sys.argv[1])
rows = []
for task in ("metric", "refusal"):
    quiet = root / f"{task}-quiet.wav"
    noisy = root / f"{task}-noisy.wav"
    with wave.open(str(quiet), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 16000)
        params = wav.getparams()
        samples = [v for (v,) in struct.iter_unpack("<h", wav.readframes(wav.getnframes()))]
    sigma = math.sqrt(sum(s*s for s in samples) / len(samples)) / math.sqrt(10)
    rng = random.Random(223)
    mixed = [max(-32768, min(32767, round(s + rng.gauss(0, sigma)))) for s in samples]
    with wave.open(str(noisy), "wb") as wav:
        wav.setparams(params)
        wav.writeframes(struct.pack(f"<{len(mixed)}h", *mixed))
    for condition, path in (("quiet", quiet), ("noisy", noisy)):
        rows.append(dict(task=task, condition=condition, wav=path.name,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(root / "manifest.json").write_text(json.dumps({
    "speech_source": "synthetic", "noise_description": "10 dB Gaussian noise, seed 223",
    "recordings": rows}, indent=2) + "\n", encoding="utf-8")
