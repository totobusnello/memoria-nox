#!/usr/bin/env python3
"""Analyser of protocol v3 (§5). One confirmatory test (M0 against N); everything else is labelled exploratory or
descriptive (arm B, plain BM25, included: no test). Refuses a run whose last job did not end with rc 0, an incomplete
one, a manifest other than the run's, and scores or an analyser that do not match the hashes the scorer recorded.

usage: analyse.py --scores DEPOSIT_DIR/per_question.jsonl --out DIR [--manifest manifest.json]"""
import argparse
import collections
import hashlib
import json
import random
from pathlib import Path

import common

HERE = common.HERE
MARGIN = 0.05
RESAMPLES = 10_000
SEED = 1


def percentile(ordered: list, q: float) -> float:
    """Linear interpolation between order statistics."""
    k = (len(ordered) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def bootstrap(diffs: list, resamples=RESAMPLES, seed=SEED) -> list:
    """diffs: [(tid, difference)]. Clusters are resampled with replacement; the statistic is the mean per question."""
    total, n = collections.defaultdict(float), collections.Counter()
    for tid, d in diffs:
        total[tid] += d
        n[tid] += 1
    tids = sorted(total)
    rng = random.Random(seed)
    out = []
    for _ in range(resamples):
        pick = rng.choices(tids, k=len(tids))
        out.append(sum(total[t] for t in pick) / sum(n[t] for t in pick))
    return sorted(out)


def paired(rows: dict, a: str, b: str, ids: list, without_failures=False) -> dict:
    """Difference a - b of nDCG@10 over the questions `ids`."""
    if without_failures:
        ids = [i for i in ids if not rows[i, a]["flags"] and not rows[i, b]["flags"]]
    if not ids:
        return {"questions": 0}
    diffs = [(rows[i, a]["tid"], rows[i, a]["ndcg10"] - rows[i, b]["ndcg10"]) for i in ids]
    boot = bootstrap(diffs)
    return {"comparison": f"{a} - {b}", "questions": len(ids), "clusters": len({t for t, _ in diffs}),
            f"mean_{a}": sum(rows[i, a]["ndcg10"] for i in ids) / len(ids),
            f"mean_{b}": sum(rows[i, b]["ndcg10"] for i in ids) / len(ids),
            "difference": sum(d for _, d in diffs) / len(ids),
            "ci95": [percentile(boot, 0.025), percentile(boot, 0.975)],
            "ci90": [percentile(boot, 0.05), percentile(boot, 0.95)]}


def reading(test: dict) -> dict:
    lo, hi = test["ci90"]
    equivalent = -MARGIN < lo and hi < MARGIN
    text = "equivalent" if equivalent else "equivalence not shown"
    low95, high95 = test["ci95"]
    if not equivalent and (low95 > 0 or high95 < 0):
        a, b = test["comparison"].split(" - ")
        text += f"; {a if low95 > 0 else b} higher (95% interval excludes zero)"
    return {**test, "margin": MARGIN, "equivalent": equivalent, "reading": text}


def analyse(questions: list, manifest: dict) -> dict:
    rows = {}
    for q in questions:
        if (q["id"], q["arm"]) in rows:
            raise SystemExit(f"two rows for history {q['id']} arm {q['arm']}")
        rows[q["id"], q["arm"]] = q
    ids = [r["id"] for r in manifest["retained"] if r["gold"]]
    sample = sorted(set(manifest["sample_ids"]) & set(ids))
    expected = {(i, a) for i in ids for a in ("N", "M0", "B")} | {(i, "MN") for i in sample}
    if set(rows) != expected:
        raise SystemExit(f"run incomplete or foreign: {len(expected - set(rows))} questions missing, "
                         f"{len(set(rows) - expected)} unexpected")
    primary = reading(paired(rows, "M0", "N", ids))
    mn = paired(rows, "MN", "N", sample)
    mn.pop("ci90")
    scope = {"N": ids, "M0": ids, "MN": sample, "B": ids}
    mean = lambda arm, key, over: sum(rows[i, arm][key] for i in over) / len(over) if over else None
    categories = collections.defaultdict(list)
    for r in manifest["retained"]:
        if r["gold"]:
            categories[r["category"]].append(r["id"])
    sensitivity = paired(rows, "M0", "N", ids, without_failures=True)
    mn_sensitivity = paired(rows, "MN", "N", sample, without_failures=True)
    mn_sensitivity.pop("ci90", None)

    def against_b(arm, **kw):  # descriptive: a 95% interval, no test
        t = paired(rows, arm, "B", ids, **kw)
        t.pop("ci90", None)
        return t
    return {
        "method": {"outcome": "nDCG@10 of retrieval of marked turns", "bootstrap": "paired, clustered by tid, percentile",
                   "resamples": RESAMPLES, "seed": SEED, "rng": "Python random.Random.choices"},
        "removed_questions_without_gold": len(manifest["retained"]) - len(ids),
        "confirmatory": primary,
        "exploratory": {
            "MN_results_without_provenance": {
                "results": sum(rows[i, "MN"].get("results_without_provenance", 0) for i in sample),
                "questions": sum(bool(rows[i, "MN"].get("results_without_provenance", 0)) for i in sample)},
            "MN_minus_N": {**mn, "label": "exploratory; one realisation; no equivalence, difference or cost claim"},
            "ndcg10_by_category": {c: {"questions": len(v), "N": mean("N", "ndcg10", v), "M0": mean("M0", "ndcg10", v),
                                       "MN_questions": len(set(v) & set(sample)),
                                       "MN": mean("MN", "ndcg10", [i for i in v if i in set(sample)])}
                                   for c, v in sorted(categories.items())},
            "bm25_ndcg10_by_category": {c: mean("B", "ndcg10", v) for c, v in sorted(categories.items())},
        },
        "descriptive_against_bm25": {
            "label": "descriptive; no test and no claim of equivalence or superiority",
            "N_minus_B": against_b("N"), "M0_minus_B": against_b("M0")},
        "descriptive": {arm: {"questions": len(v), "ndcg10": mean(arm, "ndcg10", v),
                              "recall10": mean(arm, "recall10", v),
                              "flags": dict(collections.Counter(f for i in v for f in rows[i, arm]["flags"])),
                              "questions_scored_zero_by_failure": sum(bool(rows[i, arm]["flags"]) for i in v)}
                        for arm, v in scope.items()},
        "sensitivity_without_technical_failures": {
            "label": "never replaces the primary analysis; a pair is dropped when either arm failed. For B, a search that "
                     "returns nothing follows from the arm's own rule (no token shared with the question), so dropping "
                     "those pairs conditions the comparisons with B on lexical coverage",
            "M0_minus_N": sensitivity, "MN_minus_N": mn_sensitivity,
            "N_minus_B": against_b("N", without_failures=True), "M0_minus_B": against_b("M0", without_failures=True)},
    }


def markdown(a: dict) -> str:
    f = lambda x: "-" if x is None else f"{x:.4f}"
    ci = lambda c: f"[{c[0]:+.4f}, {c[1]:+.4f}]"
    p, mn = a["confirmatory"], a["exploratory"]["MN_minus_N"]
    out = ["# Protocol v3: results", "", "## Confirmatory: M0 against N (retrieval of marked turns, nDCG@10)", "",
           f"Questions {p['questions']}, clusters {p['clusters']}. N {f(p['mean_N'])}, M0 {f(p['mean_M0'])}, "
           f"M0 - N {p['difference']:+.4f}, 90% interval {ci(p['ci90'])}, 95% interval {ci(p['ci95'])}, "
           f"margin {p['margin']}.", "", f"Reading: **{p['reading']}**.", "", "## Descriptive", "",
           "| Arm | Questions | nDCG@10 | recall@10 | Scored 0 by failure |", "|---|---|---|---|---|"]
    out += [f"| {arm} | {v['questions']} | {f(v['ndcg10'])} | {f(v['recall10'])} | {v['questions_scored_zero_by_failure']} |"
            for arm, v in a["descriptive"].items()]
    b = a["descriptive_against_bm25"]
    out += ["", "## Against plain BM25 (B)", "", b["label"] + "."]
    out += [f"- {name}: {t['questions']} questions, {t['difference']:+.4f}, 95% interval {ci(t['ci95'])}"
            for name, t in b.items() if name != "label"]
    out += ["", "## Exploratory", "",
            f"MN - N on {mn['questions']} questions: {mn['difference']:+.4f}, 95% interval {ci(mn['ci95'])}. "
            f"{mn['label']}.", "",
            "MN results without provenance: {results} in {questions} questions.".format(
                **a["exploratory"]["MN_results_without_provenance"]), "", "| Category | Questions | N | M0 | MN (questions) | B |", "|---|---|---|---|---|---|"]
    bm25 = a["exploratory"]["bm25_ndcg10_by_category"]
    out += [f"| {c} | {v['questions']} | {f(v['N'])} | {f(v['M0'])} | {f(v['MN'])} ({v['MN_questions']}) | {f(bm25[c])} |"
            for c, v in a["exploratory"]["ndcg10_by_category"].items()]
    s = a["sensitivity_without_technical_failures"]
    out += ["", "## Sensitivity: without technical failures", "", s["label"] + "."]
    for name in ("M0_minus_N", "MN_minus_N", "N_minus_B", "M0_minus_B"):
        t = s[name]
        out.append(f"- {name}: {t['questions']} questions"
                   + (f", {t['difference']:+.4f}, 95% interval {ci(t['ci95'])}" if t["questions"] else ""))
    out += ["", f"Questions removed for having no marked turn: {a['removed_questions_without_gold']}."]
    return "\n".join(out) + "\n"


def load(scores: Path, manifest: Path) -> tuple:
    """(rows, manifest, hashes of the inputs), checked against what score.py wrote beside the scores."""
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    sums = dict(reversed(line.split("  ", 1)) for line in (scores.parent / "SHA256SUMS").read_text().splitlines())
    for p in (scores, scores.parent / "config.json"):
        if sums.get(p.name) != sha(p):
            raise SystemExit(f"{p.name} differs from SHA256SUMS")
    config = json.loads((scores.parent / "config.json").read_text())
    if not config["run"]["complete"]:
        rc = config["run"]["rc"]
        raise SystemExit(f"run aborted ({'no job_end' if rc is None else f'rc={rc}'}): no test is reported")
    if sha(manifest) != config["pins"]["manifest_sha256"]:
        raise SystemExit("this manifest is not the one the run started with")
    if sha(HERE / "analyse.py") != config["scoring_code_sha256"]["analyse.py"]:
        raise SystemExit("this analyser is not the one recorded by the scorer")
    inputs = {"manifest_sha256": sha(manifest), "scores_sha256": sha(scores), "analyser_sha256": sha(HERE / "analyse.py")}
    return [json.loads(x) for x in scores.read_text().splitlines()], json.loads(manifest.read_text()), inputs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    a = ap.parse_args()
    questions, manifest, inputs = load(a.scores, a.manifest)
    result = {**analyse(questions, manifest), "inputs": inputs}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "analysis.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    (a.out / "analysis.md").write_text(markdown(result))
    print(markdown(result), end="")


if __name__ == "__main__":
    main()
