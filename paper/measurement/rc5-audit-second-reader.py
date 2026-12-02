"""Second, blind reader of the protocol v2 fact-to-source audit (protocol §12.1, added 2026-12-02).

The first reading of the 60 sampled M1 records (`data/rc5/M1-audit-judged.json`) was made by one
reader who knew the arm and the hypothesis. This script asks a second reader that knows neither:
OpenAI's Decisions API (`gpt-6-luna`), a bounded judge with no free-text field, so its verdict
cannot contradict a sentence it wrote. It sees, for each record, only the memory record and the
full text of the document Mem0 credited it to. It is not shown the dataset, the chunk id, the
stratum, the arm, the first reader's label, or what the audit is for. Records are sent in a
seeded random order.

The rule is the first reader's rule, word for word in substance: the record is supported when the
credited text states its core claim; details that can only come from neighbouring turns (speaker
names, the date of the session) are tolerated. The source is never truncated: showing the second
reader less text than the first had fabricates disagreement in one direction (measured in this
repository on 2026-10-22).

Usage:
  OPENAI_API_KEY=... python3 rc5-audit-second-reader.py <M1-audit-sample.json> <M1-audit-judged.json> <out.json>
  SMOKE_N=2 ... runs two records and writes nothing.

Agreement with the first reader is Cohen's kappa at the pre-stated cut p > 0.5; cuts 0.3 and 0.7 are
reported beside it so the reader sees what the number owes to the cut.
"""
import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ["OPENAI_API_KEY"]
MODEL = os.environ.get("JUDGE_MODEL", "gpt-6-luna")
API = "https://api.openai.com/v1/decisions"
WORKERS = int(os.environ.get("JUDGE_WORKERS", "6"))
SMOKE = int(os.environ.get("SMOKE_N", "0"))
CUTS = (0.3, 0.5, 0.7)
PRIMARY = 0.5
SEED = 42

SUPPORTED = (
    "The SOURCE TEXT states the core claim of the MEMORY RECORD. A paraphrase counts. Details of the "
    "record that could only come from the surrounding conversation, such as who is speaking to whom "
    "or the date of the session, are tolerated: judge whether the central fact itself is stated in "
    "the SOURCE TEXT. It does NOT count when the central fact is absent from the SOURCE TEXT, appears "
    "there only as a topic without the claimed content, or is stated about a different person.")

LEVELS = [
    {"label": "not_stated", "description": "The central fact of the MEMORY RECORD is not stated in "
                                           "the SOURCE TEXT."},
    {"label": "partly_stated", "description": "The SOURCE TEXT states part of the central fact; "
                                              "another essential part is missing from it."},
    {"label": "stated", "description": "The SOURCE TEXT states the central fact of the MEMORY "
                                       "RECORD, in any wording."},
]


def decide(fact, source):
    body = {"model": MODEL,
            "input": f"SOURCE TEXT:\n---\n{source}\n---\n\nMEMORY RECORD:\n---\n{fact}\n---",
            "questions": [
                {"type": "predicate", "name": "supported", "instructions": SUPPORTED},
                {"type": "score", "name": "level",
                 "instructions": "Which of these best describes how the SOURCE TEXT relates to the "
                                 "MEMORY RECORD?", "levels": LEVELS}]}
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {KEY}"})
    last = None
    for a in range(5):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode()[:300]}"
            if e.code in (400, 401, 403, 404):
                break
            time.sleep(2 * (a + 1))
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
            time.sleep(2 * (a + 1))
    raise RuntimeError(str(last))


def pull(d):
    """An empty extraction raises: a missing predicate must never read as probability 0."""
    ans = {a["name"]: a for a in d.get("answers", [])}
    if "supported" not in ans or ans["supported"].get("probability") is None:
        raise RuntimeError(f"envelope without the predicate: keys={list(d)[:6]} answers={list(ans)}")
    lv = ans.get("level", {})
    return {"p_supported": ans["supported"]["probability"],
            "level": lv.get("score"),
            "level_probs": {x["label"]: x["probability"] for x in lv.get("probabilities", [])}}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po


def wilson(k, n, z=1.96):
    if n == 0:
        return [float("nan")] * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def main():
    sample = json.load(open(sys.argv[1], encoding="utf-8"))
    first = {str(it["id"]): it for it in json.load(open(sys.argv[2], encoding="utf-8"))["items"]}
    out_path = sys.argv[3]
    if len(sample) != 60 or set(first) != {str(r["id"]) for r in sample}:
        sys.exit("sample and first reading do not hold the same 60 ids")
    order = list(sample)
    random.Random(SEED).shuffle(order)
    if SMOKE:
        order = order[:SMOKE]
    t0 = time.time()

    def run(r):
        try:
            d = decide(r["fact"], r["source"])
            return r, pull(d), (d.get("usage") or {}), None
        except Exception as e:  # noqa: BLE001
            return r, None, {}, f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        res = list(ex.map(run, order))
    errs = [(r["id"], e) for r, _, _, e in res if e]
    for i, e in errs:
        print("ERR", i, e[:200])
    if SMOKE:
        for r, g, u, _ in res:
            print(r["id"], g, u)
        return
    if errs:
        sys.exit(f"{len(errs)} records without a verdict; nothing written")

    items = []
    for r, g, u, _ in res:
        f = first[str(r["id"])]
        items.append({"n": f["n"], "id": r["id"], "dataset": f["dataset"], "chunk_id": f["chunk_id"],
                      "first_supported": f["supported"], **g,
                      "input_tokens": u.get("input_tokens")})
    items.sort(key=lambda x: int(x["n"]))

    def strata(rows):
        out = {"all": rows,
               "locomo": [x for x in rows if x["dataset"] == "locomo"],
               "longmemeval": [x for x in rows if x["dataset"] == "longmemeval"]}
        return out

    report = {"judge": MODEL, "api": API, "seed": SEED, "primary_cut": PRIMARY,
              "rule": SUPPORTED, "seconds": round(time.time() - t0, 1),
              "input_tokens": sum(x["input_tokens"] or 0 for x in items), "cuts": {}}
    for cut in CUTS:
        c = {}
        for name, rows in strata(items).items():
            a = [bool(x["first_supported"]) for x in rows]
            b = [x["p_supported"] > cut for x in rows]
            k, po = kappa(a, b) if rows else (float("nan"), float("nan"))
            c[name] = {"n": len(rows), "second_supported": sum(b),
                       "second_rate": round(sum(b) / len(rows), 3) if rows else None,
                       "second_wilson95": wilson(sum(b), len(rows)),
                       "first_supported": sum(a),
                       "agreement": round(po, 3), "kappa": round(k, 3) if k == k else None,
                       "first_yes_second_no": sum(1 for x, y in zip(a, b) if x and not y),
                       "first_no_second_yes": sum(1 for x, y in zip(a, b) if y and not x)}
        report["cuts"][str(cut)] = c
    report["items"] = items
    json.dump(report, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    p = report["cuts"][str(PRIMARY)]
    for name in ("all", "locomo", "longmemeval"):
        s = p[name]
        print(f"{name:12s} n={s['n']:3d} second {s['second_supported']:2d} ({s['second_rate']}) "
              f"first {s['first_supported']:2d} agree {s['agreement']} kappa {s['kappa']} "
              f"[1y2n {s['first_yes_second_no']}, 1n2y {s['first_no_second_yes']}]")
    print(f"seconds {report['seconds']} input_tokens {report['input_tokens']}")


if __name__ == "__main__":
    main()
