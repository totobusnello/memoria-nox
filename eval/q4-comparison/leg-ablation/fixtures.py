"""Tiny synthetic `w-full` tree for the tests: no real data, opaque keys."""
from __future__ import annotations

import json
from pathlib import Path

import analyze
import scorer

QIDS = ["q1", "q2", "q3", "q4_abs"]


def make_table() -> list[dict]:
    rows = []
    for i, q in enumerate(QIDS):
        sess = {f"s{i}{j}": f"{q}::sess{j}" for j in range(6)}
        rows.append({"store_key": f"sk{i}", "question_id": q, "base_id": q.replace("_abs", ""),
                     "question_type": "single-session-user" if i % 2 else "multi-session",
                     "gold_keys": [f"s{i}0"], "sessions": sess})
    return rows


def units_for(sk_i: int, order: list[int]) -> list[dict]:
    return [{"rank": r + 1, "unit_id": str(100 * sk_i + j), "session_key": f"s{sk_i}{j}", "score": 1.0 / (r + 1)}
            for r, j in enumerate(order)]


def build_work(root: Path, perturb: bool = False) -> Path:
    work = Path(root) / "w-full"
    (work / "input").mkdir(parents=True)
    table = make_table()
    (work / "input" / "scorer-table.jsonl").write_text("\n".join(json.dumps(t) for t in table) + "\n")
    arms_raw = {}
    for ai, arm in enumerate(scorer.ARMS):
        recs = []
        (work / "arms").mkdir(exist_ok=True)
        for i, t in enumerate(table):
            sk = t["store_key"]
            order = [(i + ai + k) % 6 for k in range(6)]
            units = units_for(i, order)
            att = work / "attempts" / arm / sk / "att1"
            att.mkdir(parents=True)
            (att / "result.json").write_text(json.dumps(
                {"units": units, "legs": {"fts": "ok"}, "requested_depth": 6, "returned": 6, "query_vector": [0.1]}))
            sdir = work / "state" / arm
            sdir.mkdir(parents=True, exist_ok=True)
            (sdir / f"{sk}.json").write_text(json.dumps(
                {"state": "valid", "scored_attempt": 1,
                 "attempts": [{"attempt": 1, "exit": 0, "dir": f"/root/lme-s/w-full/attempts/{arm}/{sk}/att1"}]}))
            recs.append({"store_key": sk, "state": "valid", "units": units, "attempts": 1,
                         "legs": {"fts": "ok"}, "requested_depth": 6, "returned": 6})
        arms_raw[arm] = recs
        (work / "arms" / f"{arm}.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    tab = analyze.index_table(table)
    rep = analyze.to_json_value(scorer.report(tab, arms_raw))
    (work / "report.json").write_text(json.dumps(rep, indent=2, sort_keys=True) + "\n")
    if perturb:  # change one unit of the preserved arms file only (the attempt keeps the original)
        f = work / "arms" / "M0.jsonl"
        lines = f.read_text().splitlines()
        r = json.loads(lines[0])
        r["units"][0]["score"] = 99.0
        lines[0] = json.dumps(r)
        f.write_text("\n".join(lines) + "\n")
    return work
