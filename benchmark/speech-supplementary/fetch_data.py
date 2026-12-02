"""Fetch the Timers and Such v1.0 `test-real` split (CC0, real human speech) into a local folder.

Only the 243 files listed in inputs.sha256 are fetched (about 33 MB), by HTTP range request from
the 13 GB Zenodo archive. Each member's zip CRC-32 is checked on extraction and every file's
SHA-256 is then checked against inputs.sha256. The synthetic (TTS) splits are never fetched.
Keep the folder outside the repository: the recordings are not committed.

    python benchmark/speech-supplementary/fetch_data.py OUT_DIR
"""
import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from remote_zip import central_directory, get  # noqa: E402

URL = "https://zenodo.org/records/4623772/files/timers-and-such-v1.0.zip?download=1"
MANIFEST = Path(__file__).resolve().with_name("inputs.sha256")


def main():
    out = Path(sys.argv[1]).resolve()
    expected = dict(reversed(line.split(" *", 1)) for line in MANIFEST.read_text().splitlines())
    missing = [n for n, d in expected.items()
               if not (out / n).is_file() or hashlib.sha256((out / n).read_bytes()).hexdigest() != d]
    if missing:
        entries = central_directory(URL)
        for name in missing:
            dst = out / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(get(URL, entries, name))
    bad = [n for n, d in expected.items() if hashlib.sha256((out / n).read_bytes()).hexdigest() != d]
    if bad:
        raise SystemExit(f"SHA-256 mismatch for {len(bad)} files, e.g. {bad[0]}")
    print(f"{len(expected)} files verified in {out} ({len(missing)} fetched)")


if __name__ == "__main__":
    main()
