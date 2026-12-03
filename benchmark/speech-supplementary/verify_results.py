"""Independent re-check of the supplementary results (separate code path from the harness).

- Re-hashes every input WAV and compares with results.json and data/inputs.sha256.
- Recomputes every per-clip WER with its own word-level edit distance (not repo wer()).
- Recomputes corpus totals, per-speaker and per-intent WER from the stored hypotheses.
- Re-derives the 20-run agent subset from the CSV alone (first path per speaker) and checks
  that the agent results used exactly those clips, both conditions, and the refusal label.

    python benchmark/speech-supplementary/verify_results.py ASR.json AGENT.json DATA
"""
import csv, hashlib, json, re, sys
from pathlib import Path

DATA = Path(sys.argv[3]).resolve()  # folder written by fetch_data.py
MANIFEST = Path(__file__).resolve().with_name("inputs.sha256")
problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


def edits(ref, hyp):
    r, h = re.findall(r"[a-z0-9]+", ref.lower()), re.findall(r"[a-z0-9]+", hyp.lower())
    d = [[i + j if i * j == 0 else 0 for j in range(len(h) + 1)] for i in range(len(r) + 1)]
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1]))
    return d[-1][-1], len(r)


asr = json.load(open(sys.argv[1], encoding="utf-8"))
agent = json.load(open(sys.argv[2], encoding="utf-8"))
manifest = {}
for line in MANIFEST.read_text().splitlines():
    digest, name = line.split(" *", 1)
    manifest[name] = digest
rows = sorted(csv.DictReader(open(DATA / "test-real.csv", encoding="utf-8")), key=lambda r: r["path"])
check(len(asr["results"]) == len(rows) == 240, "row count")
check([x["path"] for x in asr["results"]] == [r["path"] for r in rows], "row order/paths differ from CSV")

totals = {}
for x, r in zip(asr["results"], rows):
    actual = hashlib.sha256((DATA / x["path"]).read_bytes()).hexdigest()
    check(actual == x["sha256"] == manifest[x["path"]], f"hash {x['path']}")
    check(x["reference"] == r["transcription"], f"reference text {x['path']}")
    for cond, ref_key, hyp_key, stored in (
        ("strict_as_recorded", "reference", "hyp_as_recorded", "wer_strict_as_recorded"),
        ("strict_added_gaussian_10db", "reference", "hyp_added_gaussian_10db", "wer_strict_added_gaussian_10db"),
        ("normalised_as_recorded", "reference_norm", "hyp_as_recorded_norm", "wer_norm_as_recorded"),
        ("normalised_added_gaussian_10db", "reference_norm", "hyp_added_gaussian_10db_norm", "wer_norm_added_gaussian_10db")):
        e, n = edits(x[ref_key], x[hyp_key])
        check(abs(e / n - x[stored]) < 1e-9, f"per-clip WER {cond} {x['path']}")
        t = totals.setdefault(cond, [0, 0, 0])
        t[0] += e; t[1] += n; t[2] += e == 0
for cond, (e, n, exact) in totals.items():
    s = asr["summary"][cond]
    check((s["word_errors"], s["reference_words"], s["exact_match_utterances"]) == (e, n, exact),
          f"corpus totals {cond}: stored {s['word_errors']}/{s['reference_words']} vs {e}/{n}")
    print(f"{cond:32s} {e:4d}/{n:4d} = {e / n:.4f}  exact {exact}/240")

for field, key in (("speaker", "by_speaker_normalised"), ("intent", "by_intent_normalised")):
    for value, stored in asr["summary"][key].items():
        sub = [x for x in asr["results"] if x[field] == value]
        for cond, hk in (("as_recorded", "hyp_as_recorded_norm"), ("added_gaussian_10db", "hyp_added_gaussian_10db_norm")):
            e = sum(edits(x["reference_norm"], x[hk])[0] for x in sub)
            n = sum(edits(x["reference_norm"], x[hk])[1] for x in sub)
            check(round(e / n, 4) == stored[cond], f"{key} {value} {cond}")

first = {}
for r in rows:
    first.setdefault(r["speakerId"], r)
expected = [(r["path"], c) for r in first.values() for c in ("as_recorded", "added_gaussian_10db")]
check([(x["source_path"], x["condition"]) for x in agent["results"]] == expected, "agent subset differs from the pre-set rule")
check(all("Timer" in r["semantics"] or "Alarm" in r["semantics"] or "Math" in r["semantics"] or "Conversion" in r["semantics"]
          for r in first.values()), "subset contains an unexpected intent")
for x in agent["results"]:
    if x["condition"] == "as_recorded":
        check(x["sha256"] == manifest[x["source_path"]], f"agent input hash {x['source_path']}")
    check(x["appropriate_refusal"] == (x.get("completed") is True and x.get("answer", "").startswith(agent["refusal_prefix"])),
          f"agent refusal label {x['source_path']} {x['condition']}")
print("agent:", json.dumps(agent["summary"]))
print("PROBLEMS:", problems if problems else "none")
sys.exit(1 if problems else 0)
