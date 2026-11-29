"""Local CPU Whisper adapter. Model weights must already exist in a local directory."""
import hashlib
import io
import os
from pathlib import Path


def model_digest(root: Path) -> str:
    """SHA-256 over named files and their contents, in lexical order."""
    names = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
    result = hashlib.sha256()
    for name in names:
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(f"missing local model file: {name}")
        result.update(name.encode("ascii") + b"\0")
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                result.update(block)
    return "sha256:" + result.hexdigest()


class LocalSpeech:
    def __init__(self, model_dir: str):
        os.environ["HF_HUB_OFFLINE"] = "1"
        from faster_whisper import WhisperModel
        root = Path(model_dir).resolve(strict=True)
        self.digest = model_digest(root)
        self.model = WhisperModel(str(root), device="cpu", compute_type="int8", local_files_only=True)

    def transcribe(self, audio: bytes) -> str:
        segments, _ = self.model.transcribe(io.BytesIO(audio), language="en", beam_size=5)
        return " ".join(segment.text.strip() for segment in segments).strip()
