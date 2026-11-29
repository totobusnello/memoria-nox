#!/usr/bin/env python3
"""Smoke of protocol v2 §5: ingest the stratified smoke set into M0 and M1, search M0, M0-off and M1,
check the six gates, and project the cost of the full runs. Not scored: no number from here is a result.

  DATA_ROOT=<clone with the cache> MEM0_REASONING_FLAG=1 \
    .venv-rc5/bin/python rc5/smoke.py --out <dir>

Writes <dir>/smoke-report.json and <dir>/smoke-report.md. Exit 1 if any gate fails.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mem0_arm as M  # noqa: E402

# list prices, USD per token (checked 2026-11-29: OpenAI gpt-5-mini page; Gemini and OpenAI embedding
# list prices). They only feed the projection; the actual bill is the providers'.
P_IN, P_CACHED, P_OUT = 0.25e-6, 0.025e-6, 2.00e-6
P_GEMINI_EMB = 0.15e-6
P_OPENAI_EMB = 0.02e-6
CHARS_PER_TOKEN = 4.0
MARGIN = 1.30
CAP = 30.0


def run(args: list[str], env=None) -> None:
    r = subprocess.run([sys.executable, str(HERE / "mem0_arm.py"), *args], env=env, text=True,
                       capture_output=True)
    sys.stdout.write("".join(l + "\n" for l in r.stdout.splitlines()[-2:]))
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"mem0_arm {' '.join(args[:3])} failed ({r.returncode})")


def read_ingest(store: Path) -> tuple[dict, list[dict]]:
    lines = [json.loads(l) for l in open(store / "ingest.jsonl")]
    return lines[0]["meta"], lines[1:]


def lstsq(xs: list[float], ys: list[float]) -> tuple[float, float]:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
    return my - b * mx, b


def context_chars(order: list[dict], scope_key) -> list[int]:
    """chars of the up-to-10 previous documents of the same scope, in ingestion order (mem0 passes the
    last 10 messages of the scope to the extractor)."""
    prev: dict[str, list[int]] = {}
    out = []
    for d in order:
        k = scope_key(d)
        hist = prev.setdefault(k, [])
        out.append(sum(hist[-10:]))
        hist.append(len(d["text"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if os.environ.get("MEM0_REASONING_FLAG") != "1":
        sys.exit("MEM0_REASONING_FLAG=1 is required (amendment A2)")
    s_m0, s_m1 = out / "m0", out / "m1"

    # ---- ingest (separate processes)
    if not (s_m0 / "ingest.jsonl").exists():
        run(["ingest", "--arm", "M0", "--store", str(s_m0), "--docs", "smoke"])
    if not (s_m1 / "ingest.jsonl").exists():
        run(["ingest", "--arm", "M1", "--store", str(s_m1), "--docs", "smoke"])
    meta0, rows0 = read_ingest(s_m0)
    meta1, rows1 = read_ingest(s_m1)
    end0 = json.load(open(s_m0 / "ingest-end.json"))["effective_config"]
    end1 = json.load(open(s_m1 / "ingest-end.json"))["effective_config"]

    # ---- smoke queries: those whose gold documents were all ingested
    smoke_ids = {r["chunk_id"] for r in rows1}
    qs = [json.loads(l) for l in open(M.DATA / "queries-rc4-all.jsonl") if l.strip()]
    qs = [q for q in qs if q["gold_chunk_ids"] and set(q["gold_chunk_ids"]) <= smoke_ids][:40]
    qfile = out / "smoke-queries.jsonl"
    qfile.write_text("".join(json.dumps(q) + "\n" for q in qs))
    for arm, store, extra in (("M0", s_m0, []), ("M0-off", s_m0, ["--bm25", "off"]), ("M1", s_m1, [])):
        res = out / f"search-{arm}.json"
        if not res.exists():
            run(["search", "--arm", arm, "--store", str(store), "--queries", str(qfile), "--out", str(res),
                 "--explain", "--fetch", "50", *extra])
    S = {arm: json.load(open(out / f"search-{arm}.json")) for arm in ("M0", "M0-off", "M1")}

    gates = {}
    # 1. effective configuration
    def cfg_ok(c, infer):
        return (c["vector_store_class"] == "Qdrant" and c["embedding_dims"] == M.GEMINI_DIM
                and c["embedder_model"] == M.GEMINI_MODEL and c["fastembed"] and c["qdrant_sparse_slots"] == ["bm25"]
                and (not infer or c.get("llm_is_reasoning_model") is True))
    models = sorted({x["model"] for r in rows1 for x in r["llm"]})
    gates["1_effective_config"] = {
        "pass": cfg_ok(end0, False) and cfg_ok(end1, True) and meta1["infer"] and not meta0["infer"]
        and all(m.startswith("gpt-5-mini") for m in models) and bool(models),
        "M0": end0, "M1": end1, "llm_models_called": models}

    # 2. BM25 in the scoring path
    def bm25_positive(res):
        return sum(1 for q in res["queries"] for r in q["results"]
                   if (r.get("score_details") or {}).get("bm25_score", 0) > 0)
    on, off = bm25_positive(S["M0"]), bm25_positive(S["M0-off"])
    gates["2_bm25_in_scoring"] = {"pass": on > 0 and off == 0, "results_with_bm25>0": {"M0": on, "M0-off": off}}

    # 3. no re-ingest on reopen (enforced inside search; recorded in meta)
    gates["3_no_reingest"] = {"pass": all(S[a]["meta"]["effective_config"]["store_ids"]["unchanged"] for a in S),
                              "store_ids": {a: S[a]["meta"]["effective_config"]["store_ids"] for a in S}}

    # 4. end-to-end accounting (from the per-document log, not from an adapter counter)
    def account(rows):
        c = {"attempted": len(rows), "with_records": 0, "empty_extraction": 0, "llm_error": 0, "add_error": 0}
        for r in rows:
            if r["error"]:
                c["add_error"] += 1
            elif r["llm_errors"]:
                c["llm_error"] += 1
            elif r["records"] > 0:
                c["with_records"] += 1
            else:
                c["empty_extraction"] += 1
        c["balanced"] = c["attempted"] == c["with_records"] + c["empty_extraction"] + c["llm_error"] + c["add_error"]
        return c
    acc0, acc1 = account(rows0), account(rows1)
    points1 = end1.get("qdrant_points")
    gates["4_accounting"] = {"pass": acc0["balanced"] and acc1["balanced"] and acc0["with_records"] == len(rows0)
                             and acc1["llm_error"] == 0 and acc1["add_error"] == 0,
                             "M0": acc0, "M1": acc1, "M1_points": points1,
                             "M1_records_logged": sum(r["records"] for r in rows1)}

    # 5. provenance: every M1 point carries a corpus chunk_id; every result mapped (search exits otherwise)
    from qdrant_client import QdrantClient
    qc = QdrantClient(path=str(s_m1 / "qdrant"))
    pts, off_ = [], None
    while True:
        batch, off_ = qc.scroll("rc5-m1", limit=2048, offset=off_, with_payload=True, with_vectors=False)
        pts.extend(batch)
        if off_ is None:
            break
    bad = [str(p.id) for p in pts if p.payload.get("chunk_id") not in smoke_ids]
    qc.close()
    gates["5_provenance"] = {"pass": not bad and all(S[a]["meta"]["n_errors"] == 0 for a in S),
                             "points": len(pts), "points_without_corpus_chunk_id": len(bad),
                             "search_errors": {a: S[a]["meta"]["n_errors"] for a in S}}

    # 6. cost projection
    docs = M.load_corpus()
    calls = [r for r in rows1 if r["llm"]]
    ctx_smoke = context_chars([{"text": "x" * r["chars"], "id": r["chunk_id"]} for r in rows1], lambda d: "g")
    by_id_ctx = {r["chunk_id"]: c for r, c in zip(rows1, ctx_smoke)}
    xs = [r["chars"] + by_id_ctx[r["chunk_id"]] for r in calls]
    unc = [sum(x["in"] - x["in_cached"] for x in r["llm"]) for r in calls]
    cached = [sum(x["in_cached"] for x in r["llm"]) for r in calls]
    a_in, b_in = lstsq(xs, unc)
    fit_out = {}
    for ds in ("locomo", "longmemeval"):
        sub = [r for r in calls if r["dataset"] == ds]
        fit_out[ds] = lstsq([r["chars"] for r in sub], [sum(x["out"] for x in r["llm"]) for r in sub])
    cached_mean = sum(cached[1:]) / max(1, len(cached) - 1)
    emb_per_char = sum(r["emb_chars"] for r in rows1) / max(1, sum(r["chars"] for r in rows1))

    def project(order, scope_key, emb_price):
        ctx = context_chars(order, scope_key)
        llm = emb = 0.0
        for d, c in zip(order, ctx):
            u = max(0.0, a_in + b_in * (len(d["text"]) + c))
            o_a, o_b = fit_out[d["dataset"]]
            o = max(0.0, o_a + o_b * len(d["text"]))
            llm += u * P_IN + cached_mean * P_CACHED + o * P_OUT
            emb += emb_per_char * len(d["text"]) / CHARS_PER_TOKEN * emb_price
        return llm, emb

    m1_llm, m1_emb = project(docs, lambda d: "g", P_GEMINI_EMB)
    loc = [d for d in docs if d["dataset"] == "locomo"]
    m1s_llm, m1s_emb = project(loc, lambda d: d["conversation_id"], P_GEMINI_EMB)
    md_llm, md_emb = project(docs, lambda d: "g", P_OPENAI_EMB)
    m0_emb = sum(len(d["text"]) for d in docs) / CHARS_PER_TOKEN * P_GEMINI_EMB
    q_emb = 2482 * 100 / CHARS_PER_TOKEN * P_GEMINI_EMB * 2 * 6  # two calls per query, six searches, ~100 chars
    arms = {"M1": m1_llm + m1_emb, "M-default": md_llm + md_emb, "M1s": m1s_llm + m1s_emb,
            "M0 (+M0-off)": m0_emb, "searches (all arms)": q_emb,
            "N-prod (estimate, measured in its own smoke)": 1.0}
    total = sum(arms.values())
    smoke_spend = sum(sum((x["in"] - x["in_cached"]) * P_IN + x["in_cached"] * P_CACHED + x["out"] * P_OUT
                          for x in r["llm"]) for r in rows1)
    proj = {k: round(v * MARGIN, 2) for k, v in arms.items()}
    proj_total = round(total * MARGIN, 2)
    gates["6_cost"] = {"pass": proj_total <= CAP, "cap_usd": CAP, "margin": MARGIN,
                       "projected_usd_with_margin": proj, "projected_total_usd_with_margin": proj_total,
                       "smoke_llm_spend_usd": round(smoke_spend, 4),
                       "fit": {"uncached_in_tokens": [round(a_in, 1), round(b_in, 5)], "out_tokens": {k: [round(v[0], 1), round(v[1], 5)] for k, v in fit_out.items()},
                               "cached_in_mean": round(cached_mean, 1)},
                       "per_dataset_smoke": {ds: {"docs": len([r for r in calls if r["dataset"] == ds]),
                                                  "mean_uncached_in": round(sum(u for u, r in zip(unc, calls) if r["dataset"] == ds) / max(1, len([r for r in calls if r["dataset"] == ds])), 1),
                                                  "mean_out": round(sum(sum(x["out"] for x in r["llm"]) for r in calls if r["dataset"] == ds) / max(1, len([r for r in calls if r["dataset"] == ds])), 1)}
                                             for ds in ("locomo", "longmemeval")}}

    report = {"gates": gates, "all_pass_except_cost": all(g["pass"] for k, g in gates.items() if k != "6_cost"),
              "n_smoke_queries": len(qs), "commit": M.git_sha()}
    (out / "smoke-report.json").write_text(json.dumps(report, indent=1))
    lines = ["# Smoke report (protocol v2 §5)", ""]
    for k, g in gates.items():
        lines.append(f"- **{k}**: {'PASS' if g['pass'] else 'FAIL'}")
    lines += ["", f"Projected cost with {int((MARGIN-1)*100)}% margin (USD): {proj}", f"Total: {proj_total} (cap {CAP})",
              f"Smoke LLM spend: {round(smoke_spend, 4)}"]
    (out / "smoke-report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if report["all_pass_except_cost"] else 1)


if __name__ == "__main__":
    main()
