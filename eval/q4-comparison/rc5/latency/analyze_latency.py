"""Analysis of the same-host latency run (protocol v2 §12.2).

Per arm: median and p90 of per-query wall time (the arm's own `latency_ms`, which spans the whole
search call: query embedding over the network, the provider call for query expansion where the
system makes one, and local retrieval). Warm-up queries are dropped. Intervals by bootstrap over
queries (10,000 resamples, seed 42); the ratio to N-prod is paired, query by query. Steal is the
share of CPU time stolen by the hypervisor during each arm's processes.

  python3 analyze_latency.py <blocks dir> <out dir> <report.json>
"""
import json
import random
import statistics
import sys
from pathlib import Path

ARMS = ["Ncore", "Nprod", "Nprod-noexp", "M0", "M1", "Mdefault"]
REF = "Nprod"
B, SEED = 10_000, 42

blocks, out, rep = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
man = json.loads((blocks / "manifest.json").read_text())
warm = set(man["warmup"])
sample = [q for b in man["blocks"] for q in b["queries"]]
lat, errors, missing = {}, {}, {}
for arm in ARMS:
    lat[arm], errors[arm] = {}, 0
    for b in range(len(man["blocks"])):
        f = out / f"{arm}-b{b}.json"
        if not f.exists():
            missing.setdefault(arm, []).append(b)
            continue
        for q in json.loads(f.read_text())["queries"]:
            if q["question_id"] in warm:
                continue
            if q["error"]:
                errors[arm] += 1
                continue
            lat[arm][q["question_id"]] = q["latency_ms"]
if missing:
    sys.exit(f"missing outputs: {missing}")

steps = [json.loads(l) for l in (out / "steps.jsonl").read_text().splitlines() if l.strip()]
steal = {}
for s in steps:
    st0, tot0 = map(int, s["steal0"].split())
    st1, tot1 = map(int, s["steal1"].split())
    steal.setdefault(s["arm"], []).append((st1 - st0) / max(1, tot1 - tot0))


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


rng = random.Random(SEED)
common = [q for q in sample if all(q in lat[a] for a in ARMS)]
idx = [[rng.randrange(len(common)) for _ in common] for _ in range(B)]
res = {"n_sample": len(sample), "n_common": len(common), "errors": errors, "arms": {}}
for arm in ARMS:
    xs = [lat[arm][q] for q in common]
    meds = sorted(statistics.median(xs[i] for i in ix) for ix in idx)
    ratio = [lat[arm][q] / lat[REF][q] for q in common]
    rmeds = sorted(statistics.median(ratio[i] for i in ix) for ix in idx)
    res["arms"][arm] = {
        "median_ms": round(statistics.median(xs), 1),
        "median_ci95": [round(meds[int(0.025 * B)], 1), round(meds[int(0.975 * B)], 1)],
        "p90_ms": round(pct(xs, 0.9), 1),
        "median_ratio_to_Nprod": round(statistics.median(ratio), 3),
        "ratio_ci95": [round(rmeds[int(0.025 * B)], 3), round(rmeds[int(0.975 * B)], 3)],
        "steal_mean": round(statistics.mean(steal.get(arm, [0])), 4),
        "steal_max": round(max(steal.get(arm, [0])), 4),
    }
res["steps_nonzero_exit"] = [s for s in steps if s["exit"] != 0]
rep.write_text(json.dumps(res, indent=1))
print(f"queries {res['n_common']}/{res['n_sample']}  errors {errors}")
for arm, r in res["arms"].items():
    print(f"{arm:12s} median {r['median_ms']:8.1f} {r['median_ci95']}  p90 {r['p90_ms']:8.1f}  "
          f"x N-prod {r['median_ratio_to_Nprod']} {r['ratio_ci95']}  steal {r['steal_mean']:.2%}/{r['steal_max']:.2%}")
