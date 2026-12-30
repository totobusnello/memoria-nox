#!/usr/bin/env python3
"""Scorer of protocol v3 (§4) and builder of the deposit of §9. Copies ids, numbers and code names only, field by
field: no dataset text reaches --out.

Refuses a manifest, or scoring code, other than the ones the run started with. A scorer or analyser changed after the
run started needs a new external version (--amended-deposit, checked as in §8.5), recorded in the output. The output
says how the run ended; analyse.py refuses one that did not end with rc 0.

usage: score.py --work DIR --out NEW_DIR [--manifest manifest.json] [--amended-deposit DEPOSIT.json]"""
import argparse
import collections
import hashlib
import json
import math
import re
from pathlib import Path

import common
import journal
import run_full

HERE = common.HERE
TECHNICAL = ("adapter_failed", "ingestion_incomplete", "empty_store", "search_error", "no_results")
CALL_KEYS = ("kind", "model", "status", "in", "cached", "out", "chars", "bytes", "ms", "error", "unconfirmed")


def type_only(error: str) -> str:
    """An error is deposited as a type name; anything else could quote dataset text."""
    return error if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", str(error)) else "unsanitised"


def provenance(ingest: dict) -> dict:
    """memory id -> turns whose add call created or updated it (§3, MN attribution)."""
    out = collections.defaultdict(set)
    for t in ingest["per_turn"]:
        for e in t.get("events", []):
            if e["event"] in ("ADD", "UPDATE"):
                out[e["id"]].add(t["turn"])
    return {k: sorted(v) for k, v in out.items()}


def ranked(results: list, memories: dict = None) -> list:
    """§4: ascending expansion at each rank, first position wins, cut at 10, not refilled. memories (MN only) is the
    sole source of turns: a result without provenance holds its position as None, which matches no marked turn."""
    if memories is None:
        return common.ranked_turns([{"turns": [t for t in r["turns"] if t is not None]} for r in results[: common.TOP_K]])
    out = []
    for r in results[: common.TOP_K]:
        turns = memories.get(r.get("id"))
        out += [t for t in turns if t not in out] if turns else [None]
    return out[: common.TOP_K]


def ndcg(order: list, gold: list) -> float:
    wanted = set(gold)
    dcg = sum(1 / math.log2(i + 2) for i, t in enumerate(order[: common.TOP_K]) if t in wanted)
    return dcg / sum(1 / math.log2(i + 2) for i in range(min(len(wanted), common.TOP_K)))


def recall(order: list, gold: list) -> float:
    return len(set(order[: common.TOP_K]) & set(gold)) / len(set(gold))


def question_row(meta: dict, arm: str, flags: list, ingest, search) -> dict:
    query = search["queries"][0] if search else {"results": [], "attempts": 0}
    memories = (provenance(ingest) if ingest else {}) if arm == "MN" else None
    order = ranked(query["results"], memories)
    failed = bool(set(flags) & set(TECHNICAL))
    return {"id": meta["id"], "tid": meta["tid"], "category": meta["category"], "arm": arm, "gold": meta["gold"],
            "ranked_turns": order, "ndcg10": 0.0 if failed else ndcg(order, meta["gold"]),
            "recall10": 0.0 if failed else recall(order, meta["gold"]), "flags": flags,
            "search_attempts": query["attempts"],
            "results_without_provenance": 0 if memories is None else sum(
                r.get("id") not in memories for r in query["results"][: common.TOP_K]),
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
            # as timed by the adapter around the whole search call; None: no search, or the adapter does not time it
            "search_ms": search["queries"][0].get("ms") if search else None, "chars_per_token": cpt,
            "provider_s": {k: round(sum(c.get("ms", 0) for c in v) / 1000, 3) for k, v in calls.items()},
            "calls": len(everything),
            "failed_calls": sum(not 200 <= (c.get("status") or 0) < 300 for c in everything),
            "usd": round(sum(journal.cost(c, cpt) for c in everything), 8)}


def run_status(ledger: list) -> dict:
    """How the last job that started ended. Only rc 0 is a complete run; no job_end: killed or still running."""
    last = max(i for i, r in enumerate(ledger) if r["event"] == "job_start")
    end = next((r for r in ledger[last:] if r["event"] == "job_end"), {})
    return {"complete": end.get("rc") == 0, "rc": end.get("rc"), "reason": end.get("reason")}


def check_frozen(pins: dict, manifest_path: Path, amended, previous: dict = None) -> dict:
    """The hashes of the scoring code used, after checking manifest and code against the run."""
    if run_full.sha_file(manifest_path) != pins["manifest_sha256"]:
        raise SystemExit("this manifest is not the one the run started with")
    used = run_full.hashes(run_full.SCORING_CODE)
    shared = run_full.hashes(("common.py", "journal.py"))
    want = {**pins["scoring_code_sha256"], **{p: pins["adapter_code_sha256"][p] for p in shared}}
    have = {**used, **shared}
    if amended:  # adapter code (common.py, journal.py) stays the run's; only scorer and analyser may change
        try:
            run_full.check_version(amended, previous)
        except ValueError as e:
            raise SystemExit(f"amended deposit refused: {e}")
        want.update({p: amended["code_sha256"][p] for p in run_full.SCORING_CODE})
    differ = [p for p in have if have[p] != want[p]]
    if differ:
        raise SystemExit(f"code differs from the deposited one: {', '.join(differ)}")
    return used


def score(work: Path, manifest_path: Path, out: Path, amended: dict = None) -> dict:
    ledger = journal.read(work / "ledger.jsonl")
    starts = [r for r in ledger if r["event"] == "job_start"]
    if not starts:
        raise SystemExit(f"no run in {work}")
    deposits = []
    for r in starts:
        if r.get("deposit") and r["deposit"] not in deposits:
            deposits.append(r["deposit"])
    used = check_frozen(starts[0]["pins"], manifest_path, amended, deposits[-1] if deposits else None)
    manifest = json.loads(manifest_path.read_text())
    meta = {r["id"]: r for r in manifest["retained"]}
    cpt = {r["id"]: r["chars_per_token"] for r in ledger if r["event"] == "history"}
    units = {(r["id"], r["arm"]): r for r in ledger if r["event"] == "unit_done"}
    out.mkdir(parents=True)

    def call_rows(hid, arm, calls, done):
        return [{"id": hid, "arm": arm, "step": s, "unit_done": done,
                 **{k: type_only(c[k]) if k == "error" else c[k] for k in CALL_KEYS if k in c}}
                for s, v in calls.items() for c in v]

    def unit_calls(d):
        return {s: journal.calls(d / f"calls-{s}.jsonl") for s in ("ingest", "search")}

    questions, rows, all_calls, memories = [], [], [], {}
    for (hid, arm), unit in sorted(units.items()):
        d = work / f"h{hid}" / arm
        load = lambda p: json.loads(p.read_text()) if journal.confirmed(p) else None
        ingest, search = load(d / "ingest.json"), load(d / "search.json")
        calls = unit_calls(d)
        questions.append(question_row(meta[hid], arm, unit["flags"], ingest, search))
        rows.append(unit_row(meta[hid], unit, ingest, search, calls, cpt[hid]))
        all_calls += call_rows(hid, arm, calls, True)
        if arm == "MN" and ingest:
            memories[str(hid)] = provenance(ingest)

    # calls of units that never reached unit_done (the run stopped inside them) are spend as well
    unfinished = {arm: 0.0 for arm in common.FULL_ARMS}
    for d in sorted(work.glob("h*/*")):
        if d.parent.name[1:].isdigit() and d.name in unfinished and (int(d.parent.name[1:]), d.name) not in units:
            hid, calls = int(d.parent.name[1:]), unit_calls(d)
            all_calls += call_rows(hid, d.name, calls, False)
            unfinished[d.name] += sum(journal.cost(c, cpt[hid]) for v in calls.values() for c in v)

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
        c["usd_unfinished_units"] = round(unfinished[arm], 4)
    dump("costs.json", costs)
    dump("chars-per-token.json", {str(h): v for h, v in cpt.items()})
    dump("runs.json", [r for r in ledger if r["event"] in ("job_end", "attempt_started", "attempt_failed")]
         + [{"event": r["event"], "at": r["at"], "cap": r["cap"], "prior_usd": r["prior_usd"]} for r in starts])
    pins = {k: v for k, v in starts[0]["pins"].items() if k != "host"}  # the host name is private
    dump("config.json", {"pins": pins, "deposit": starts[0]["deposit"], "amended_deposit": amended,
                         "run_deposits": deposits, "run": run_status(ledger),
                         "gate": starts[0]["gate"], "price_usd_per_token": common.PRICE,
                         "unconfirmed_bound": {"input": "request bytes", "llm_output_tokens": journal.MAX_OUTPUT_TOKENS},
                         "scoring_code_sha256": used})
    for name in run_full.FROZEN + ("PROTOCOL.md",):  # the sources used, scorer and analyser included
        (out / "code" / name).parent.mkdir(parents=True, exist_ok=True)
        (out / "code" / name).write_bytes((HERE / name).read_bytes())
    log = work / "driver.log"  # written by the driver alone: ids, counts and error types
    (out / "driver.log").write_text(log.read_text() if log.exists() else "")
    # stores are not deposited (they hold text): their manifest is, to check the two copies kept
    stores = sorted(p for p in work.glob("h*/*/store/**/*") if p.is_file())
    (out / "stores.sha256").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(work)}\n" for p in stores))
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out)}\n" for p in sorted(out.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS"))
    return {"units": len(units), "store_files": len(stores)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    ap.add_argument("--amended-deposit", type=Path)
    a = ap.parse_args()
    amended = json.loads(a.amended_deposit.read_text()) if a.amended_deposit else None
    print(json.dumps(score(a.work.resolve(), a.manifest, a.out, amended)))


if __name__ == "__main__":
    main()
