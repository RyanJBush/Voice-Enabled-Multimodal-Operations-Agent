"""POST-HOC sensitivity analysis of text normalisation (added after the results were seen).

The pre-registered normaliser in run_asr.py is unchanged and its numbers remain the reported
"normalised" figures. Reading the failures showed two scoring artefacts, not recognition errors:

1. Clock times. References write "4:22PM"; Whisper writes "4.22 p.m.". The pre-registered rules
   read "4.22" as a decimal ("four point two two") and missed "4:22PM" (no word boundary before PM).
2. Negative numbers. References write "-49"; Whisper writes "negative 49" or "minus 49". The
   pre-registered rules turn "-" into a space, dropping the sign from the reference.

This script re-scores the stored hypotheses (no ASR re-run) with only those two extra rules,
using the same wer(). It never replaces the pre-registered results.

    python benchmark/speech-supplementary/posthoc_normalisation.py ASR_RESULTS.json OUT.json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from run_asr import normalise  # noqa: E402
from benchmark.run import wer  # noqa: E402

RULES = [
    "clock time H:MM or H.MM followed by am/pm -> 'H MM am|pm' (and H:00 -> H), on both sides",
    "leading minus sign '-N' -> 'minus N'; the word 'negative' -> 'minus', on both sides",
]


def posthoc(text):
    t = re.sub(r"(?<![\d.])(\d{1,2})[:.](\d{2})\s*([ap])\.?\s?m\b\.?", r"\1 \2 \3m", text, flags=re.I)
    t = re.sub(r"(?<![\d.])(\d{1,2}):(\d{2})(?!\d)", r"\1 \2", t)
    t = re.sub(r"(?<![\d.])(\d{1,2}) 00 ([ap]m)", r"\1 \2", t, flags=re.I)
    t = re.sub(r"(?<![\w.])-(\d)", r"minus \1", t)
    t = re.sub(r"\bnegative\b", "minus", t, flags=re.I)
    return normalise(t)


def corpus(pairs):
    words = sum(len(ref.split()) for ref, _ in pairs)
    errors = sum(round(wer(ref, hyp) * len(ref.split())) for ref, hyp in pairs)
    return {"reference_words": words, "word_errors": errors, "wer": round(errors / words, 4),
            "exact_match_utterances": sum(wer(ref, hyp) == 0 for ref, hyp in pairs)}


def main():
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rows = report["results"]
    out = {"analysis": "POST-HOC normalisation sensitivity (not pre-registered; does not replace the reported results)",
           "extra_rules": RULES, "source_results_sha256": __import__("hashlib").sha256(Path(sys.argv[1]).read_bytes()).hexdigest()}
    for cond, key in (("as_recorded", "hyp_as_recorded"), ("added_gaussian_10db", "hyp_added_gaussian_10db")):
        out[cond] = corpus([(posthoc(r["reference"]), posthoc(r[key])) for r in rows])
        out[cond]["by_intent"] = {i: corpus([(posthoc(r["reference"]), posthoc(r[key])) for r in rows if r["intent"] == i])["wer"]
                                  for i in sorted({r["intent"] for r in rows})}
    Path(sys.argv[2]).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
