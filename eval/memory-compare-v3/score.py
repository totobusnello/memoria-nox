#!/usr/bin/env python3
"""Scorer of protocol v3 (§4) and builder of the deposit of §9. Copies ids, numbers and code names only, field by
field: no dataset text reaches --out.

usage: score.py --work DIR --out NEW_DIR [--manifest manifest.json]"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path

import common
import journal

HERE = common.HERE
TECHNICAL = ("adapter_failed", "ingestion_incomplete", "empty_store", "search_error", "no_results")
CALL_KEYS = ("kind", "model", "status", "in", "cached", "out", "chars", "ms", "error", "unconfirmed")


def provenance(ingest: dict) -> dict:
    """memory id -> turns whose add call created or updated it (§3, MN attribution)."""
    out = collections.defaultdict(set)
    for t in ingest["per_turn"]:
        for e in t.get("events", []):
            if e["event"] in ("ADD", "UPDATE"):
                out[e["id"]].add(t["turn"])
    return {k: sorted(v) for k, v in out.items()}


def ranked(results: list, memories: dict) -> list:
    """§4: ascending expansion at each rank, first position wins, cut at 10, not refilled."""
    rows = [{"turns": [t for t in (memories.get(r.get("id")) or r["turns"]) if t is not None]} for r in results]
    return common.ranked_turns(rows[: common.TOP_K])


def ndcg(order: list, gold: list) -> float:
    wanted = set(gold)
    dcg = sum(1 / math.log2(i + 2) for i, t in enumerate(order[: common.TOP_K]) if t in wanted)
    return dcg / sum(1 / math.log2(i + 2) for i in range(min(len(wanted), common.TOP_K)))


def recall(order: list, gold: list) -> float:
    return len(set(order[: common.TOP_K]) & set(gold)) / len(set(gold))


def question_row(meta: dict, arm: str, flags: list, ingest, search) -> dict:
    query = search["queries"][0] if search else {"results": [], "attempts": 0}
    memories = provenance(ingest) if ingest and arm != "N" else {}
    order = ranked(query["results"], memories)
    failed = bool(set(flags) & set(TECHNICAL))
    return {"id": meta["id"], "tid": meta["tid"], "category": meta["category"], "arm": arm, "gold": meta["gold"],
            "ranked_turns": order, "ndcg10": 0.0 if failed else ndcg(order, meta["gold"]),
            "recall10": 0.0 if failed else recall(order, meta["gold"]), "flags": flags,
            "search_attempts": query["attempts"],
            "results": [{"id": r.get("id"), "turns": r["turns"], "score": r.get("score"),
                         "legs": {k: r.get("legs", {}).get(k) for k in ("dense", "lexical", "entity")}}
                        for r in query["results"]]}


def unit_row(meta: dict, unit: dict, ingest, search, calls: dict, cpt: float) -> dict:
    per_turn = ingest["per_turn"] if ingest else []
    everything = calls["ingest"] + calls["search"]
    return {"id": meta["id"], "arm": unit["arm"], "arm_order": unit["order"], "position": unit["position"],
            "turns": meta["turns"], "store": ingest["store"] if ingest else None,
            "config": {**(ingest or {}).get("config", {}), **(search or {}).get("config", {})},
            "warnings": {"ingest": (ingest or {}).get("warnings", {}), "search": (search or {}).get("warnings", {})},
            "other_hosts": {**(ingest or {}).get("other_hosts", {}), **(search or {}).get("other_hosts", {})},
            "write_failures": sum(bool(t.get("failed", t.get("error"))) for t in per_turn),
            "turns_without_record": meta["turns"] - ingest["store"]["turns_with_record"] if ingest else meta["turns"],
            "turns_retried": sum(t.get("attempts", 1) > 1 for t in per_turn),
            "ingest_wall_s": round(sum(t.get("ms", 0) for t in per_turn) / 1000, 3),
            "provider_s": {k: round(sum(c.get("ms", 0) for c in v) / 1000, 3) for k, v in calls.items()},
            "calls": len(everything),
            "failed_calls": sum(not 200 <= (c.get("status") or 0) < 300 for c in everything),
            "usd": round(sum(journal.cost(c, cpt) for c in everything), 8)}


def score(work: Path, manifest: dict, out: Path) -> dict:
    ledger = journal.read(work / "ledger.jsonl")
    meta = {r["id"]: r for r in manifest["retained"]}
    cpt = {r["id"]: r["chars_per_token"] for r in ledger if r["event"] == "history"}
    units = {(r["id"], r["arm"]): r for r in ledger if r["event"] == "unit_done"}
    out.mkdir(parents=True)
    questions, rows, all_calls, memories = [], [], [], {}
    for (hid, arm), unit in sorted(units.items()):
        d = work / f"h{hid}" / arm
        load = lambda p: json.loads(p.read_text()) if p.exists() else None
        ingest, search = load(d / "ingest.json"), load(d / "search.json")
        calls = {s: journal.calls(d / f"calls-{s}.jsonl") for s in ("ingest", "search")}
        questions.append(question_row(meta[hid], arm, unit["flags"], ingest, search))
        rows.append(unit_row(meta[hid], unit, ingest, search, calls, cpt[hid]))
        all_calls += [{"id": hid, "arm": arm, "step": s, **{k: c[k] for k in CALL_KEYS if k in c}}
                      for s, v in calls.items() for c in v]
        if arm == "MN" and ingest:
            memories[str(hid)] = provenance(ingest)

    def jsonl(name, items):
        (out / name).write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in items))

    def dump(name, value):
        (out / name).write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")

    jsonl("per_question.jsonl", questions)
    jsonl("units.jsonl", rows)
    jsonl("calls.jsonl", all_calls)
    dump("provenance-mn.json", memories)
    costs = {arm: {k: round(sum(r[k] for r in rows if r["arm"] == arm), 4) for k in ("usd", "ingest_wall_s", "calls")}
             for arm in common.FULL_ARMS}
    for arm, c in costs.items():
        for step in ("ingest", "search"):
            c[f"provider_s_{step}"] = round(sum(r["provider_s"][step] for r in rows if r["arm"] == arm), 2)
    dump("costs.json", costs)
    dump("runs.json", [r for r in ledger if r["event"] in ("job_end", "attempt_failed")]
         + [{k: r[k] for k in ("event", "at", "cap", "prior_usd")} for r in ledger if r["event"] == "job_start"])
    starts = [r for r in ledger if r["event"] == "job_start"]
    pins = {k: v for k, v in starts[0]["pins"].items() if k != "host"} if starts else None  # the host name is private
    dump("config.json", {"pins": pins,
                         "deposit": starts[0]["deposit"] if starts else None,
                         "gate": starts[0]["gate"] if starts else None, "price_usd_per_token": common.PRICE,
                         "unconfirmed_usd": journal.UNCONFIRMED_USD,
                         "scoring_code_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                                                 for p in ("score.py", "analyse.py")}})
    log = work / "driver.log"  # written by the driver alone: ids, counts and error types
    (out / "driver.log").write_text(log.read_text() if log.exists() else "")
    # stores are not deposited (they hold text): their manifest is, to check the two copies kept
    stores = sorted(p for p in work.glob("h*/*/store/**/*") if p.is_file())
    (out / "stores.sha256").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(work)}\n" for p in stores))
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(out.iterdir())
        if p.name != "SHA256SUMS"))
    return {"units": len(units), "store_files": len(stores)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    a = ap.parse_args()
    print(json.dumps(score(a.work.resolve(), json.loads(a.manifest.read_text()), a.out)))


if __name__ == "__main__":
    main()
