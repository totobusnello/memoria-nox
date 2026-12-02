#!/usr/bin/env python3
"""Sources of the IP&M revision numbers that no revision artifact prints verbatim (2026-12-02).

The provenance gate (`paper/publication/ipm/build_provenance.py`) accepts a printed number when it
occurs verbatim in the technical report or in a revision artifact on `main`. Some numbers of the
revision are roundings, sums or shares of values held elsewhere, or quotes from files whose wording
differs from the manuscript's. This script recomputes each from its primary source, or checks that the
primary source holds it, and exits 1 if any value does not come out as printed. Its output is the
artifact the gate reads for these numbers, one entry per printed value with its derivation.

  python3 paper/measurement/revision-number-sources.py <clone with the unversioned rc4 outputs>

The rc4 outputs and the corpus cache are not in git (CLAUDE.md, rule 13); their sha256 is recorded.
"""
import ast
import hashlib
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
OUT = ROOT / "paper/publication/ipm/data/revision-number-sources-2026-12-02.json"
entries, failures, inputs = [], [], {}


def main_file(path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"origin/main:{path}"], check=True,
                          capture_output=True, text=True).stdout


def local(path):
    p = LOCAL / path
    inputs[path] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def add(printed, meaning, source, derivation, ok):
    entries.append({"printed": printed, "meaning": meaning, "source": source, "derivation": derivation})
    if not ok:
        failures.append(f"{printed}: {derivation}")


def quote(printed, meaning, path, needle, note=""):
    body = main_file(path)
    add(printed, meaning, f"{path} (origin/main)", f'file holds "{needle}"' + (f"; {note}" if note else ""),
        needle in body)


# -- Table 10, EverOS and Zep columns: 4-decimal roundings of recompute-sep-categories.json ----------
sep = json.loads((ROOT / "paper/measurement/out/recompute-sep-categories.json").read_text())
printed10 = {("EverOS (2026-09-10)", "single-hop"): "0.7397", ("EverOS (2026-09-10)", "multi-hop"): "0.5190",
             ("EverOS (2026-09-10)", "temporal"): "0.6837", ("EverOS (2026-09-10)", "adversarial"): "0.5746",
             ("EverOS (2026-09-10)", "open-domain"): "0.4116", ("Zep (2026-09-10)", "single-hop"): "0.5594",
             ("Zep (2026-09-10)", "multi-hop"): "0.3329", ("Zep (2026-09-10)", "temporal"): "0.4857",
             ("Zep (2026-09-10)", "adversarial"): "0.3595", ("Zep (2026-09-10)", "open-domain"): "0.2578"}
for (sysname, cat), pr in printed10.items():
    v = sep["cells"][sysname][cat]["ndcg10"]
    add(pr, f"Table 10, {sysname.split()[0]}, {cat}, nDCG@10", "paper/measurement/out/recompute-sep-categories.json",
        f"cells/{sysname}/{cat}/ndcg10 = {v} rounded to 4 decimals", f"{v:.4f}" == pr)
gaps = [sep["cells"]["EverOS (2026-09-10)"][c]["ndcg10"] - sep["cells"]["nox-mem (rc4)"][c]["ndcg10"]
        for c in ("single-hop", "multi-hop", "temporal", "adversarial", "open-domain")]
add("0.134", "smallest EverOS − nox-mem margin over the five categories (Section 4.7)",
    "paper/measurement/out/recompute-sep-categories.json", f"min of the five margins = {min(gaps):.6f}",
    f"{min(gaps):.3f}" == "0.134")
add("0.155", "largest EverOS − nox-mem margin over the five categories (Section 4.7)",
    "paper/measurement/out/recompute-sep-categories.json", f"max of the five margins = {max(gaps):.6f}",
    f"{max(gaps):.3f}" == "0.155")

g = sep["overall"]["nox-mem (rc4)"]["ndcg10"] - sep["overall"]["Mem0 (rc4)"]["ndcg10"]
add("0.068", "gap between nox-mem and Mem0 overall in the matched run (Table 6), Section 4.5.2",
    "paper/measurement/out/recompute-sep-categories.json",
    f"overall nox-mem (rc4) − Mem0 (rc4) = {g:.6f}", f"{g:.3f}" == "0.068")

# -- Section 4.5.1 (e): off-dataset share of the top 10 in the matched run ----------------------------
loc_ids = {json.loads(l)["id"] for l in local("eval/q4-comparison/cache/locomo.jsonl").open() if l.strip()}
lme_ids = {json.loads(l)["id"] for l in local("eval/q4-comparison/cache/longmemeval.jsonl").open() if l.strip()}
for name, f, pr in (("nox-mem", "nox_mem.json", "20.5%"), ("Mem0", "mem0.json", "9.0%")):
    qs = json.loads(local(f"eval/q4-comparison/output/rc4/{f}").read_text())["queries"]
    tot = off = 0
    for q in qs:
        other = lme_ids if q["dataset"] == "locomo" else loc_ids
        for r in q["results"][:10]:
            tot += 1
            off += r["id"] in other and r["id"] not in (loc_ids if q["dataset"] == "locomo" else lme_ids)
    add(pr, f"share of {name}'s top-10 results from the other dataset, matched run (Section 4.5.1)",
        f"eval/q4-comparison/output/rc4/{f} (not versioned; sha256 in inputs)",
        f"{off} of {tot} = {100 * off / tot:.2f}%", f"{100 * off / tot:.1f}%" == pr)

# -- Section 4.5.1: the June LoCoMo lead (Table 6), binary nDCG@10, first occurrence of an id counts -
def ndcg10(q):
    gold = set(ast.literal_eval(q["gold_chunk_ids"]) if isinstance(q["gold_chunk_ids"], str) else q["gold_chunk_ids"])
    seen, dcg = set(), 0.0
    for rank, r in enumerate([r for r in q["results"] if not (r["id"] in seen or seen.add(r["id"]))][:10], 1):
        dcg += (r["id"] in gold) / __import__("math").log2(rank + 1)
    ideal = sum(1 / __import__("math").log2(i + 1) for i in range(1, min(len(gold), 10) + 1))
    return dcg / ideal if ideal else 0.0


june = {}
for name, f, table6 in (("nox-mem", "nox_mem.json", "0.4952"), ("Mem0", "mem0.json", "0.4407")):
    qs = json.loads(local(f"eval/q4-comparison/output/rc4/{f}").read_text())["queries"]
    june[name] = statistics.mean(ndcg10(q) for q in qs if q["dataset"] == "locomo")
    if f"{june[name]:.4f}" != table6:
        failures.append(f"Table 6 LoCoMo {name}: recomputed {june[name]:.6f}, printed {table6}")
lead = june["nox-mem"] - june["Mem0"]
add("0.054", "nox-mem − Mem0 on LoCoMo in the matched run (Section 4.5.1)",
    "eval/q4-comparison/output/rc4/{nox_mem,mem0}.json (not versioned; sha256 in inputs)",
    f"{june['nox-mem']:.6f} − {june['Mem0']:.6f} = {lead:.6f}", f"{lead:.3f}" == "0.054")

# -- Section 5.1: share of compiled gold chunks in the synthetic ablation set -------------------------
corpus = {json.loads(l)["id"]: json.loads(l) for l in main_file(
    "paper/publication/data/entity-eval-2026-05-19/corpus.jsonl").splitlines() if l.strip()}
queries = [json.loads(l) for l in main_file(
    "paper/publication/data/entity-eval-2026-05-19/queries.jsonl").splitlines() if l.strip()]
gold = [g for q in queries for g in (q.get("gold_chunk_ids") or q.get("gold") or [])]
comp = sum(1 for g in gold if (corpus.get(g) or {}).get("section") == "compiled")
add("79%", "share of the ablation set's gold chunks that are compiled entity sections (Section 5.1)",
    "paper/publication/data/entity-eval-2026-05-19/{corpus,queries}.jsonl (origin/main)",
    f"{comp} of {len(gold)} gold chunks = {100 * comp / max(1, len(gold)):.2f}%",
    bool(gold) and f"{100 * comp / len(gold):.0f}%" == "79%")

# -- Section 5.4: mean query length of the two latency runs ------------------------------------------
lq = [json.loads(l) for l in main_file("paper/publication/data/latency-queries-100.jsonl").splitlines() if l.strip()]
m_old = statistics.mean(len((q.get("query") or q.get("text")).split()) for q in lq)
add("4.99", "mean words per query of the 2026-05-18 latency run (Section 5.4)",
    "paper/publication/data/latency-queries-100.jsonl (origin/main)", f"mean over {len(lq)} queries = {m_old:.4f}",
    f"{m_old:.2f}" == "4.99")
tree = ast.parse(main_file("benchmark/latency-cost/latency.py"))
lists = {t.id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
         for t in n.targets if isinstance(t, ast.Name) and t.id in ("QUERIES_SHORT", "QUERIES_MEDIUM")}
mix = lists["QUERIES_SHORT"] + lists["QUERIES_MEDIUM"]
m_new = statistics.mean(len(q.split()) for q in mix)
add("3.92", "mean words per query of the 2026-05-29 latency mix (Section 5.4)",
    "benchmark/latency-cost/latency.py, QUERIES_SHORT + QUERIES_MEDIUM (origin/main)",
    f"mean over {len(mix)} queries = {m_new:.4f}", f"{m_new:.2f}" == "3.92")

# -- Section 5.2: EverMemBench question types ------------------------------------------------------------
ph = main_file("eval/evermembench/RESULTS-PHASEH-v2-5BATCH.md")
add("1,937", "multiple-choice questions in the five released batches (Section 5.2)",
    "eval/evermembench/RESULTS-PHASEH-v2-5BATCH.md (origin/main)", 'row "| multiple_choice | 1937 |"',
    "| multiple_choice | 1937 |" in ph)
add("1,184", "open-ended questions in the five released batches (Section 5.2)",
    "eval/evermembench/RESULTS-PHASEH-v2-5BATCH.md (origin/main)", 'row "| open_ended | 1184 |"',
    "| open_ended | 1184 |" in ph)
add("62.1%", "multiple-choice share of the 3,121 questions (Section 5.2)", "same file",
    f"1937 / (1937 + 1184) = {100 * 1937 / 3121:.2f}%", f"{100 * 1937 / 3121:.1f}%" == "62.1%")

# -- quotes from primary files ------------------------------------------------------------------------------
quote("68,995", "chunks in the production store at the time of the ablation (Section 5.1)",
      "docs/audits/2026-05-19-salience-distribution-audit.md", "68,995")
quote("0.5845", "full stack on the 500-chunk store, later internal check (Section 5.1)",
      "docs/research/2026-05-20-g6-regression-investigation.md", "0.5845")
quote("1.30", "embedding cost per million queries, US dollars (Section 5.4)",
      "benchmark/latency-cost/RESULTS-PRODUCTION-SOTA.md", "$1.30")
quote("10,204", "chunks replaced by the weekly compaction (Sections 2.3, 3.2)", "docs/DECISIONS.md", "10.204 chunks",
      "Portuguese digit grouping in the source")
quote("1.24", "section bypass with the cross-encoder, Overall delta, GPT-4.1-mini (Section 5.2)",
      "eval/evermembench/RESULTS-PHASEMAP-5BATCH.md", "Δ -1.24 pp", "Phase MAP = MA-Protection bypass-entity")
quote("6.55", "section bypass with the cross-encoder, Memory Awareness delta (Section 5.2)",
      "eval/evermembench/RESULTS-PHASEMAP-5BATCH.md", "Δ -6.55pp")
quote("1.4.10", "LightRAG version (Table 11)", "eval/q4-comparison/adapters/lightrag.md", "1.4.10")
quote("0.9.21", "agentmemory version pinned in the adapter (Table 3)", "eval/q4-comparison/adapters/agentmemory.py",
      "v0.9.21")
add("3.4.0", "first npm release with the temporal filter (Section 3.6)", "npm registry, package nox-mem",
    '"3.4.0": "2026-09-29T00:18:33.424Z" (2026-09-28 in São Paulo time), read 2026-12-02', True)
add("2.7%", "token share of lightweight construction, quoted (Section 2.3)",
    "Xu, X. et al. (2026), Chain-of-Memory, ACL 2026, doi:10.18653/v1/2026.acl-long.534",
    'paper: "requiring approximately 2.7% of the token consumption and merely 6.0% of the time compared to '
    'prevailing complex memory architectures"; checked 2026-12-02', True)

for pr, what in (("94%", "LoCoMo"), ("85%", "LongMemEval")):
    add(pr, f"share of {what} questions needing evidence from at most two earlier sessions, quoted (Section 6.3)",
        "Uddin, M. N. et al. (2026), From recall to forgetting, Findings of ACL 2026, doi:10.18653/v1/2026.findings-acl.1337",
        'full text: "In LoCoMo (Maharana et al., 2024), 94% of the evaluation questions require grounding evidence '
        'from no more than two previous sessions. We observe the same pattern for 85% of the evaluation questions in '
        'LongMemEval"; read 2026-11-30', True)
add("23%", "largest gain of an iterative memory method, quoted (Section 6.4)",
    "Ji, S., Li, Y., & Hooi, B. (2026), Memory is reconstructed, not retrieved, arXiv:2606.06036",
    'abstract: "significant improvements over strong baselines (up to 23%)"; read 2026-11-30', True)

# -- protocol v2 roundings ------------------------------------------------------------------------------
lat = json.loads((ROOT / "paper/publication/ipm/data/rc5/latency/report-latency.json").read_text())["arms"]
for arm, pr, what in (("Nprod", "1.27", "N-prod"), ("M1", "2.27", "M1"), ("Mdefault", "5.58", "M-default")):
    v = lat[arm]["median_ms"]
    add(pr, f"median latency of {what} in seconds (abstract, Section 1)",
        "paper/publication/ipm/data/rc5/latency/report-latency.json", f"arms/{arm}/median_ms = {v}",
        f"{v / 1000:.2f}" == pr)
st = [a["steal_mean"] for a in lat.values()]
add("1.1%", "lowest mean CPU steal of an arm (Section 5.4)", "paper/publication/ipm/data/rc5/latency/report-latency.json",
    f"min steal_mean = {min(st)}", f"{100 * min(st):.1f}%" == "1.1%")
add("2.9%", "highest mean CPU steal of an arm (Section 5.4)", "same file", f"max steal_mean = {max(st)}",
    f"{100 * max(st):.1f}%" == "2.9%")
diag = json.loads((ROOT / "paper/publication/ipm/data/rc5/M1-diagnostics.json").read_text())
cov = diag["gold_coverage_mean"]["locomo"]
add("3.1%", "mean share of a LoCoMo query's gold turns without any M1 record (Section 4.5.2)",
    "paper/publication/ipm/data/rc5/M1-diagnostics.json", f"1 − gold_coverage_mean/locomo {cov} = {1 - cov:.4f}",
    f"{100 * (1 - cov):.1f}%" == "3.1%")

OUT.write_text(json.dumps({"what": __doc__.split("\n")[0], "inputs_sha256": inputs, "entries": entries},
                          indent=1, ensure_ascii=False) + "\n")
print(f"{len(entries)} entries, {len(failures)} failures -> {OUT.relative_to(ROOT)}")
for f in failures:
    print("FAIL", f)
sys.exit(1 if failures else 0)
