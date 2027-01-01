#!/usr/bin/env python3
"""Checks manuscript.md and response-letter.md against the protocol, the pilot and the results of the run.

Exit 0 only if:
(a) every result table of the manuscript equals, cell by cell, the table built from data/analysis.json and
    data/run-facts.json;
(b) every sentence fragment that states a result is present exactly as built from those files;
(c) outside those tables and fragments, every number in the manuscript appears in PROTOCOL.md or PILOT.md, or is in
    EXTRA with the file that holds it; the letter has no other measured value;
(d) the claims in PAIRS are worded in the manuscript and in the source with the same value;
(e) the only empty marker is one [DOI-OUTPUTS] in the manuscript;
(f) data/analysis.json is the file the analyser wrote: equal to the evidence copy, whose per_question.jsonl gives the
    same means, counts and category values, and data/run-facts.json is what build_run_facts.py derives from the deposit.

Limit: (c) is membership, so two protocol numbers swapped outside PAIRS are not caught.

usage: check_numbers.py [--selftest] [--without-evidence]
--selftest changes every number inside the checked tables and fragments, one at a time, and swaps arm values and table
rows; it fails if any of those mutants passes. --without-evidence skips (f) where the evidence directory is absent.
V3_EVIDENCE overrides ~/memory-compare-v3-evidence."""
import collections
import hashlib
import json
import os
import re
import statistics
import sys
from pathlib import Path

from build_run_facts import build

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V3 = ROOT / "eval/memory-compare-v3"
EVIDENCE = Path(os.environ.get("V3_EVIDENCE", Path.home() / "memory-compare-v3-evidence"))
NUM = re.compile(r"\d+(?:[.,]\d+)*")
MARKER = re.compile(r"\[(?:RESULT|DOI)[^\]]*\]")
ARMS = ("N", "M0", "MN", "B")

A = json.loads((HERE / "data/analysis.json").read_text())
F = json.loads((HERE / "data/run-facts.json").read_text())

# number -> file (relative to ROOT) that must contain the given text
EXTRA = {
    "4,000": ("eval/q4-comparison/confirm-beam/RESULTS.md", "4,000-character context"),
    "0009": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "0007": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "5911": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "8141": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "1.0": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", '"version": "1.0"'),
    "31": ("docs/HANDOFF.md", "2026-12-31T01:43:04Z"),
    "43": ("docs/HANDOFF.md", "01:43:04Z"),
    "04": ("docs/HANDOFF.md", "01:43:04Z"),
    "01": ("docs/HANDOFF.md", "2026-12-31T01:47:37Z"),
    "47": ("docs/HANDOFF.md", "01:47:37Z"),
    "37": ("docs/HANDOFF.md", "01:47:37Z"),
}
for n, c in [("92", "aggregative"), ("94", "comparative"), ("92", "conditional"), ("91", "knowledge_update"),
             ("94", "noisy"), ("93", "post_processing"), ("93", "simple")]:
    EXTRA.setdefault(n, ("eval/memory-compare-v3/manifest.json", f'"{c}": {n}'))

# (regex that must match the manuscript, source file in V3, regex that must match the source)
PAIRS = [
    (r"\*\*649 retained histories\*\* and 91,772 turns", "PROTOCOL.md", r"91,772"),
    (r"in 50 user clusters", "PROTOCOL.md", r"There are 50 clusters"),
    (r"900 histories, 700 of them", "PROTOCOL.md", r"900 histories, 700 of them"),
    (r"\(48 histories\)", "PROTOCOL.md", r"\(48 histories\)"),
    (r"216 of the 649", "PROTOCOL.md", r"216 of the 649"),
    (r"nox-mem 3\.11\.6", "PROTOCOL.md", r"nox-mem 3\.11\.6"),
    (r"Mem0 2\.2\.1", "PILOT.md", r"mem0ai 2\.2\.1"),
    (r"200 retained histories \(28,271 turns\)", "PROTOCOL.md", r"200 retained histories.*|\(28,271 turns\)"),
    (r"margin of 0\.05", "PROTOCOL.md", r"margin\s+\*\*0\.05\*\*"),
    (r"at 5% each", "PROTOCOL.md", r"at 5% each"),
    (r"10,000 resamples and seed 1", "PROTOCOL.md", r"10,000\s+resamples,\s+seed\s+1\b"),
    (r"deviation 0\.35, intra-cluster correlation 0\.02", "PROTOCOL.md",
     r"SD 0\.35 and\s+intra-cluster correlation 0\.02"),
    (r"90% for a true difference of zero and 62% for 0\.02 \(78% and 52%", "PROTOCOL.md",
     r"90% if the true difference is zero and 62% if it is 0\.02 \(at a correlation of 0\.05: 78% and 52%\)"),
    (r"k1 1\.5, b 0\.75, epsilon 0\.25", "PROTOCOL.md", r"k1 1\.5, b 0\.75, epsilon 0\.25"),
    (r"cap is US\$ 130.*\(US\$ 1\.63\)", "PROTOCOL.md", r"--cap 130 --prior-usd 1\.63"),
    (r"US\$ 62\.61 and 37\.3 hours", "PROTOCOL.md", r"\*\*62\.61\*\* \| \*\*37\.3 h\*\*"),
    (r"79% of MN input", "PROTOCOL.md", r"79% of MN input"),
    (r"741 turns in all", "PILOT.md", r"741 in all"),
    (r"705 in MN", "PILOT.md", r"705 of the 741"),
    (r"RRF|Reciprocal Rank Fusion \(k=60\), weights 1/1, 20 full-text", "PILOT.md", r"k=60, weights 1/1, 20 FTS"),
    (r"threshold of 0\.1", "PILOT.md", r"threshold 0\.1"),
    (r"recall@10 of 0\.60", "PROTOCOL.md", r"recall@10 0\.60"),
]


def f4(x):
    return f"{x:.4f}".replace("-", "−")


def signed(x):
    return ("+" if x > 0 else "") + f4(x)


def ci(pair, fmt=f4):
    return f"[{fmt(pair[0])}, {fmt(pair[1])}]"


def manifest_facts() -> dict:
    """Cluster sizes, repeated question texts and the opened items, counted from the test manifest."""
    m = json.loads((V3 / "manifest.json").read_text())
    rows, flow = m["retained"], m["flow"]
    sizes = sorted(collections.Counter(r["tid"] for r in rows).values())
    texts = collections.defaultdict(list)
    for r in rows:
        texts[r["question_sha256"]].append(r["tid"])
    groups = [v for v in texts.values() if len(v) > 1]
    return {"questions": len(rows), "min": sizes[0], "max": sizes[-1], "median": statistics.median(sizes),
            "texts": len(texts), "in_groups": sum(map(len, groups)), "groups": len(groups),
            "across": sum(len(set(v)) > 1 for v in groups), "opened": flow["opened_matched_once"],
            "opened_elsewhere": flow["opened_matched_once"] - flow["excluded"]["opened"]}


def references() -> str:
    """The reference list of the manuscript, built from the table of references.md."""
    rows = [x.split("|") for x in (HERE / "references.md").read_text().splitlines()
            if x.startswith("| ") and not x.startswith(("| Key", "| Item"))]
    main = sorted((r[2].strip(), r[3].strip()) for r in rows if len(r) == 6)
    own = [(r[1].strip(), r[2].strip()) for r in rows if len(r) == 5]
    return ("## References\n\n" + "".join(f"- {c} {k}\n" for c, k in main)
            + "\nSoftware and the author's own records:\n\n" + "".join(f"- {c}: {k}\n" for c, k in own))


def expected():
    """(tables of the manuscript by section number, fragments of the manuscript, fragments of the letter)."""
    c, d, e = A["confirmatory"], A["descriptive"], A["exploratory"]
    mn, vs_b, sens = e["MN_minus_N"], A["descriptive_against_bm25"], A["sensitivity_without_technical_failures"]
    cats, bm = e["ndcg10_by_category"], e["bm25_ndcg10_by_category"]
    arms, n, m0, b = F["arms"], d["N"]["ndcg10"], d["M0"]["ndcg10"], d["B"]["ndcg10"]
    if c["reading"] != "equivalent" or not c["equivalent"]:
        sys.exit("the text is written for the reading 'equivalent'; analysis.json says otherwise")

    def contrast(name, x):
        return [name, str(x["questions"]), signed(x["difference"]), ci(x["ci95"], signed)]

    def ms(v):
        return f"{v:.0f}" if v >= 100 else f"{v:.1f}"

    tables = {
        "5.1": [[str(c["questions"]), str(c["clusters"]), f4(c["mean_N"]), f4(c["mean_M0"]), f4(c["difference"]),
                 ci(c["ci90"]), ci(c["ci95"]), f"{c['margin']:.2f}", c["reading"]]],
        "5.2": [[a + (" (exploratory)" if a == "MN" else ""), str(d[a]["questions"]), f4(d[a]["ndcg10"]),
                 f4(d[a]["recall10"]), str(d[a]["questions_scored_zero_by_failure"])] for a in ARMS],
        "5.3": [contrast("N − B", vs_b["N_minus_B"]), contrast("M0 − B", vs_b["M0_minus_B"])],
        "5.4": [["MN − N", str(mn["questions"]), f4(mn["difference"]), ci(mn["ci95"]),
                 str(e["MN_results_without_provenance"]["results"]),
                 str(e["MN_results_without_provenance"]["questions"])]],
        "5.5": [[k, str(v["questions"]), f4(v["N"]), f4(v["M0"]), f"{f4(v['MN'])} ({v['MN_questions']})", f4(bm[k])]
                for k, v in cats.items()],
        "5.6": [["M0 − N", str(sens["M0_minus_N"]["questions"]), f4(sens["M0_minus_N"]["difference"]),
                 ci(sens["M0_minus_N"]["ci95"])],
                ["MN − N", str(sens["MN_minus_N"]["questions"]), f4(sens["MN_minus_N"]["difference"]),
                 ci(sens["MN_minus_N"]["ci95"])],
                contrast("N − B", sens["N_minus_B"]), contrast("M0 − B", sens["M0_minus_B"])],
        "5.7": [[a, f"{arms[a]['turns']:,}", f"{arms[a]['usd']:.2f}", f"{arms[a]['ingest_wall_s'] / 3600:.1f}",
                 f"{arms[a]['provider_s_ingest'] / 3600:.1f}",
                 f"{ms(arms[a]['search_ms_median'])} / {ms(arms[a]['search_ms_p95'])}",
                 f"{arms[a]['searches']} / {arms[a]['distinct_queries']}"] for a in ARMS],
    }

    above = [k for k in cats if bm[k] > cats[k]["N"]]
    above_m0 = [k for k in cats if bm[k] > cats[k]["M0"]]
    m0_above = [k for k in cats if cats[k]["M0"] > cats[k]["N"]]
    # the sentences below name these categories; a different result must stop the check, not pass it
    if (above, above_m0, m0_above) != (["conditional", "knowledge_update", "post_processing"],
                                       ["comparative", "conditional", "knowledge_update", "post_processing"],
                                       ["simple"]) or not (b < m0 < n):
        sys.exit(f"category claims no longer hold: {above} {above_m0} {m0_above}")

    def pair(k, x, y):
        return f"{k} ({f4(x)} against {f4(y)})"

    g = manifest_facts()
    ms_b = arms["B"]["ingest_wall_s"] / 3600
    interval = f"[{f4(c['ci95'][0])}, {f4(c['ci95'][1])}]"
    units = sum(arms[a]["units"] for a in ARMS)
    status = arms["MN"]["failed_requests"]
    words = {1: "one", 2: "two", 5: "five"}
    run_usd = sum(arms[a]["usd"] for a in ARMS)
    long_q = arms["N"]["queries_without_dense_leg"]
    assert len(long_q) == 1 and F["job_starts"] == 1 and F["job_ends"] == [0] and F["max_attempts_per_step"] == 1
    assert F["amended_deposit"] is None and not sum(arms[a]["write_failures"] for a in ARMS)
    assert not sum(d[a]["questions_scored_zero_by_failure"] for a in ARMS)
    price, tok = F["price_usd_per_million"], F["llm_tokens"]
    odd = next(r for r in per_question_rows() if r["arm"] == "N" and r["id"] == long_q[0]) if EVIDENCE_OK else None
    odd_ndcg = f4(odd["ndcg10"]) if odd else "0.9748"

    text = [
        f"Mean nDCG@10 was {f4(n)} for nox-mem and {f4(m0)} for Mem0 without extraction; the difference M0 − N was "
        f"{f4(c['difference'])} (90% interval {ci(c['ci90'])}; 95% interval {interval}). M0 and N were equivalent "
        f"within 0.05 nDCG@10 of marked turns. The 95% interval excludes zero; under the rule fixed before the run, no "
        "direction is claimed.",
        f"Its difference from nox-mem, MN − N, was {f4(mn['difference'])} (95% interval {ci(mn['ci95'])}), and no claim "
        "is drawn from it.",
        f"scored {f4(b)} over all histories and scored above nox-mem in three of the seven categories (conditional, "
        "knowledge_update and post_processing); Mem0 without extraction scored above nox-mem in one (simple).",
        "The full run started at 2026-12-31T01:47:37Z and ended at 2027-01-01T18:14:52Z with exit code 0, as one job "
        "with no resume.",
        f"In one N search (history {long_q[0]}) the request to embed the question got no response after about five "
        "seconds. The released package then returned ten results from its lexical leg alone",
        f"POST: its nDCG@10 was {odd_ndcg}. One question out of {c['questions']} can move the point estimate of the "
        f"observed mean difference by at most 1/{c['questions']}; this bound does not apply to the ends of the intervals.",
        f"All {units} units (one history, one arm) completed, each ingestion and search on its first adapter attempt. No unit "
        "was scored zero for a technical failure, and the gold gate removed "
        f"{A['removed_questions_without_gold']} questions.",
        f"{sum(arms['N']['failed_requests'].values())} in N (the search of Section 3.8), "
        f"{sum(arms['M0']['failed_requests'].values())} in M0 and {sum(status.values())} in MN ({words[status['503']]} "
        f"with status 503, {words[status['500']]} with status 500, {words[status['None']]} with no response). "
        f"{words[arms['MN']['turns_retried']].title()} MN turn was retried at ingestion.",
        f"B has {ms_b:.1f} in the ingestion column because its index is built at search time",
        "M0 and N were equivalent within 0.05 nDCG@10 of marked turns. The 95% interval excludes zero. No direction "
        "is claimed.",
        f"{arms['MN']['turns_without_record']:,} of {arms['MN']['turns']:,} turns have no memory record tagged with "
        "their turn id in the final store.",
        f"`turns_without_record`: {arms['N']['turns_without_record']} in N, {arms['M0']['turns_without_record']} in M0, "
        f"{arms['MN']['turns_without_record']:,} in MN and {arms['B']['turns_without_record']} in B.",
        f"the margin of {c['margin']:.2f} is smaller than N − B ({vs_b['N_minus_B']['difference']:.4f}) and larger than "
        f"M0 − B ({vs_b['M0_minus_B']['difference']:.4f}).",
        f"in simple, where M0 scored {f4(cats['simple']['M0'])} and N {f4(cats['simple']['N'])}, and in post_processing "
        "and knowledge_update, where BM25 scored above N.",
        f"There are {c['clusters']} clusters, with {g['min']} to {g['max']} retained histories each "
        f"(median {g['median']:.0f}).",
        f"the {g['questions']} questions have {g['texts']} distinct texts. {g['in_groups']} histories fall in "
        f"{g['groups']} groups with identical question text, and {g['across']} of these groups span more than one `tid`.",
        f"The other {g['opened_elsewhere']} of the {g['opened']} are in categories already excluded.",
        f"The MN stores hold {arms['MN']['records']:,} records.",
        f"On these {mn['questions']} histories the mean was {f4(mn['mean_MN'])} for MN and {f4(mn['mean_N'])} for N.",
        f"BM25 scored above nox-mem in {pair('conditional', bm['conditional'], cats['conditional']['N'])}, "
        f"{pair('knowledge_update', bm['knowledge_update'], cats['knowledge_update']['N'])} and "
        f"{pair('post_processing', bm['post_processing'], cats['post_processing']['N'])}. It scored above M0 in those "
        f"three and in comparative. M0 scored above nox-mem in {pair('simple', cats['simple']['M0'], cats['simple']['N'])}.",
        f"`gemini-embedding-001` US$ {price['gemini-embedding-001']:.2f} (tokens estimated from characters); "
        f"`text-embedding-3-small` US$ {price['text-embedding-3-small']:.2f}; `gpt-5.4-mini` US$ {price['llm_in']:.2f} "
        f"input, US$ {price['llm_cached']:.3f} cached input and US$ {price['llm_out']:.2f} output.",
        f"MN used {tok['in']:,} input tokens, {100 * tok['cached'] / tok['in']:.0f}% of them cached, and "
        f"{tok['out']:,} output tokens. The run cost US$ {run_usd:.2f}; with the pilot's US$ {F['prior_usd']:.2f} the "
        f"total counted against the cap was US$ {run_usd + F['prior_usd']:.2f}.",
        f"The 95% interval, {interval}, excludes zero.",
        f"On {c['questions']} factual first-person histories of one MemBench file",
        "plain BM25 scored above nox-mem in three of the seven categories, and Mem0 without extraction did so in one.",
    ]
    letter = [
        f"M0 − N was {f4(c['difference'])} (90% interval {ci(c['ci90']).replace(', ', ', ')}; 95% interval {interval}), "
        "equivalent within 0.05. The 95% interval excludes zero and no direction is claimed.",
        "BM25 scored above nox-mem in three of seven categories and Mem0 without extraction in one",
        f"{arms['MN']['turns_without_record']:,} of {arms['MN']['turns']:,} turns have no MN memory record tagged with "
        "their turn id",
        "one nox-mem search was answered by its lexical leg alone after an embedding request got no response",
        "In this run no unit was scored zero for a technical failure in any arm",
    ]
    return tables, text, letter


def per_question_rows():
    with open(EVIDENCE / "results/per_question.jsonl") as f:
        return [json.loads(x) for x in f]


EVIDENCE_OK = (EVIDENCE / "results/per_question.jsonl").exists() and (EVIDENCE / "full-deposit/units.jsonl").exists()


def check_evidence() -> list:
    errors = []
    raw = (EVIDENCE / "results/per_question.jsonl").read_bytes()
    if json.loads((EVIDENCE / "results/analysis.json").read_text()) != A:
        errors.append("data/analysis.json differs from the analyser's output")
    if hashlib.sha256(raw).hexdigest() != A["inputs"]["scores_sha256"]:
        errors.append("per_question.jsonl is not the file analysis.json was computed from")
    analyser = hashlib.sha256((V3 / "analyse.py").read_bytes()).hexdigest()
    if analyser != A["inputs"]["analyser_sha256"]:
        errors.append("analyse.py in the repository is not the one that wrote analysis.json")
    rows = [json.loads(x) for x in raw.splitlines()]

    def mean(arm, key, cat=None, ids=None):
        v = [r[key] for r in rows if r["arm"] == arm and cat in (None, r["category"]) and (ids is None or r["id"] in ids)]
        return len(v), sum(v) / len(v)

    def same(label, got, want):
        if abs(got - want) > 1e-12:
            errors.append(f"per_question gives {got} for {label}, analysis.json {want}")

    for a in ARMS:
        for key, name in (("ndcg10", "ndcg10"), ("recall10", "recall10")):
            count, m = mean(a, key)
            same(f"{a} {name}", m, A["descriptive"][a][name])
            same(f"{a} questions", count, A["descriptive"][a]["questions"])
    for cat, v in A["exploratory"]["ndcg10_by_category"].items():
        for a in ("N", "M0", "MN"):
            same(f"{a} {cat}", mean(a, "ndcg10", cat)[1], v[a])
        same(f"MN {cat} questions", mean("MN", "ndcg10", cat)[0], v["MN_questions"])
        same(f"B {cat}", mean("B", "ndcg10", cat)[1], A["exploratory"]["bm25_ndcg10_by_category"][cat])
    sample = {r["id"] for r in rows if r["arm"] == "MN"}
    same("N on the MN sample", mean("N", "ndcg10", ids=sample)[1], A["exploratory"]["MN_minus_N"]["mean_N"])
    same("M0 - N", mean("M0", "ndcg10")[1] - mean("N", "ndcg10")[1], A["confirmatory"]["difference"])
    if build(EVIDENCE / "full-deposit") != F:
        errors.append("data/run-facts.json differs from what build_run_facts.py derives from the deposit")
    return errors


def clean(text: str) -> str:
    """Drops what is not a claim: ids, hashes, DOIs, URLs, code spans, headings' numbers, citation years."""
    text = re.sub(r"https?://\S+|10\.\d{4,}/[\w./-]*\w|arXiv:\S+|IPM-D-26-10125", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"^(#+)\s+\d+(\.\d+)*\.?", r"\1", text, flags=re.M)
    text = re.sub(r"Sections? \d(\.\d)?(, \d(\.\d)?)*", " ", text)
    text = re.sub(r"(et al\.|& \w+|Lakens|Schuirmann),? \(?(19|20)\d\d\b\)?", " ", text)
    return re.sub(r"(nDCG|recall)@10|BM25|Mem0|\bM0\b|\bRO\d|\bB?M25\b|\bk1\b|F1|sha256|\bv[23]\b", " ", text)


def table_of(text: str, number: str):
    """(data rows as cell lists, the table's lines) of the subsection '### <number>'."""
    m = re.search(rf"^### {re.escape(number)} .*?(?=^##|\Z)", text, re.M | re.S)
    lines = [r for r in m.group(0).splitlines() if r.startswith("|")] if m else []
    return [[c.strip() for c in r.strip("|").split("|")] for r in lines[2:]], lines


def check(manuscript: str, letter: str) -> list:
    errors = []
    tables, text, letter_text = expected()
    sources = (V3 / "PROTOCOL.md").read_text() + (V3 / "PILOT.md").read_text()
    residual = manuscript
    for number, want in tables.items():
        got, lines = table_of(manuscript, number)
        if got != want:
            errors.append(f"table {number}: {[r for r in got if r not in want] or 'rows missing or out of order'}")
        for line in lines:
            residual = residual.replace(line, " ")
    for fragment in text:
        if fragment not in manuscript:
            errors.append(f"result sentence missing or changed: {fragment[:90]}")
        residual = residual.replace(fragment, " ")
    if references() not in manuscript:
        errors.append("the reference list differs from the one built from references.md")
    residual = residual.replace(references(), " ")
    known = set(NUM.findall(sources))
    for n in sorted(set(NUM.findall(clean(residual)))):
        if n not in known and (n not in EXTRA or EXTRA[n][1] not in (ROOT / EXTRA[n][0]).read_text()):
            errors.append(f"number outside a checked table or sentence, not in protocol or pilot: {n}")
    flat = re.sub(r"\s+", " ", letter)
    for fragment in letter_text:
        if fragment not in flat:
            errors.append(f"letter sentence missing or changed: {fragment[:90]}")
        flat = flat.replace(fragment, " ")
    for n in re.findall(r"\d+\.\d{3,}|\b\d{1,3}(?:,\d{3})+\b", clean(flat)):
        errors.append(f"unchecked value in the letter: {n}")
    for mine, src, theirs in PAIRS:
        if not re.search(mine, manuscript):
            errors.append(f"claim missing or changed in manuscript: {mine}")
        if not re.search(theirs, (V3 / src).read_text()):
            errors.append(f"claim missing in {src}: {theirs}")
    markers = MARKER.findall(manuscript) + MARKER.findall(letter)
    if markers != ["[DOI-OUTPUTS]"]:
        errors.append(f"markers must be exactly one [DOI-OUTPUTS]: {markers}")
    return errors


def mutants(manuscript: str, letter: str):
    """(description, manuscript, letter): every number in a checked span changed, arm values and rows swapped."""
    tables, text, letter_text = expected()

    def bumped(s):
        return s[:-1] + str((int(s[-1]) + 1) % 10)

    spans = list(text)
    for number in tables:
        spans += table_of(manuscript, number)[1][2:]
    seen = set()
    for span in spans:
        start = manuscript.index(span)
        for m in re.finditer(r"\d+(?:[.,]\d+)*", span):
            # names of things, not results: nDCG@10, M0, BM25, SHA and model names
            if re.search(r"(@|\bM|BM|sha|MN −? ?)$", span[:m.start()]):
                continue
            i, j = start + m.start(), start + m.end()
            if (i, j) in seen:
                continue
            seen.add((i, j))
            yield f"number {m.group(0)} in {span[:40]!r}", manuscript[:i] + bumped(m.group(0)) + manuscript[j:], letter
        sign = span.find("−0.")
        if sign >= 0:
            yield f"sign in {span[:40]!r}", manuscript[:start + sign] + "+" + manuscript[start + sign + 1:], letter
    for number in tables:
        lines = table_of(manuscript, number)[1]
        if len(lines) > 3:
            yield (f"rows swapped in {number}",
                   manuscript.replace(f"{lines[2]}\n{lines[3]}", f"{lines[3]}\n{lines[2]}"), letter)
    n, m0 = f4(A["confirmatory"]["mean_N"]), f4(A["confirmatory"]["mean_M0"])
    yield "N and M0 swapped", manuscript.replace(n, "#").replace(m0, n).replace("#", m0), letter
    flat = re.sub(r"\s+", " ", letter)
    for span in letter_text:
        for m in re.finditer(r"\d+\.\d{3,}|\d{1,3}(?:,\d{3})+", span):
            yield f"letter {m.group(0)}", manuscript, flat.replace(span, span[:m.start()] + bumped(m.group(0)) + span[m.end():])
    yield "reference pages", manuscript.replace("422–446", "422–447"), letter
    yield "empty marker", manuscript + " [RESULT: x]", letter
    yield "unchecked number", manuscript + " The mean was 0.7123.", letter


def main() -> int:
    manuscript, letter = (HERE / "manuscript.md").read_text(), (HERE / "response-letter.md").read_text()
    errors = check(manuscript, letter)
    if EVIDENCE_OK:
        errors += check_evidence()
    elif "--without-evidence" in sys.argv:
        print("WARNING: evidence directory absent; data/ was not checked against the run")
    else:
        errors.append(f"evidence not found under {EVIDENCE} (use --without-evidence to skip)")
    for e in errors:
        print("FAIL", e)
    survived, total = [], 0
    if "--selftest" in sys.argv and not errors:
        for label, ms, lt in mutants(manuscript, letter):
            total += 1
            if not check(ms, lt):
                survived.append(label)
        for s in survived:
            print("SURVIVED", s)
        print(f"{total} mutants, {len(survived)} survived")
    tables, text, letter_text = expected()
    print(f"{len(errors)} failures; {sum(len(r) for t in tables.values() for r in t)} table cells; "
          f"{len(text) + len(letter_text)} result sentences; {len(PAIRS)} paired claims; evidence checked: {EVIDENCE_OK}")
    return 1 if errors or survived else 0


if __name__ == "__main__":
    sys.exit(main())
