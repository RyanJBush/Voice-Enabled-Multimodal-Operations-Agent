import json
from pathlib import Path

import pytest

from benchmark.speech_conditions import evaluate


def test_human_manifest_requires_consent_before_opening_audio(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"speech_source":"human", "consent_local_evaluation":False}))
    with pytest.raises(ValueError, match="consent"):
        evaluate(manifest, Path("unused"))


def test_unpaired_recordings_rejected(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"speech_source":"synthetic", "noise_description":"test", "recordings":[]}))
    with pytest.raises(ValueError, match="quiet and one noisy"):
        evaluate(manifest, Path("unused"))
