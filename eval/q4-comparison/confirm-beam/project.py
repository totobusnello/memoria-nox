"""Cost projection (PROTOCOL.md §7) and power grid (§5) of the BEAM confirmation study.

  python3 project.py --payload PAYLOAD.json --index INDEX.json --queries-dir DIR --cluster-sizes FILE
                     [--smoke-report SMOKE-REPORT.json --smoke-root ROOT] --out-projection FILE --out-power FILE
      Money: per part (smoke, remaining population) and per arm store (B, C) and split, the reservation the
      ledger would make for the payloads measured locally by measure_payload.mjs (one embedding call per chunk,
      ceil(chars/4) tokens x US$ 0.15/M x 1.2, the per-call rounding of the inline path, an upper bound for
      the batched vectorize path) plus one query embedding per eligible question. Time and disk: from the smoke
      measurements when given; otherwise reported as not measured, with the disk lower bound of the vec0
      allocation (chunks of 1,024 vectors of 3,072 float32 = 12,582,912 bytes per store and table chunk).
      Power: analyze.power_grid on the primary manifest's cluster sizes.

      With --smoke-report (run_smoke.py) and --smoke-root, the projection of the remaining population is scaled
      from the smoke's own measurements, per arm store: actual reservations / locally projected reservations,
      calls and characters per chunk, process seconds per chunk (ingest) and per search, bytes per chunk on disk.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

import analyze as an

NANO = 1_000_000_000
EMBED_NUSD_PER_TOKEN = 150
MARGIN = 1.2
VEC0_CHUNK_BYTES = 12_582_912
CAP_USD = 35.0


def reserve_nusd(tokens: int) -> int:
    return math.ceil(tokens * EMBED_NUSD_PER_TOKEN * MARGIN)


def projection(payload: dict, index: dict, query_chars: dict[str, list[int]], smoke: dict | None) -> dict:
    parts = collections.defaultdict(lambda: collections.Counter())
    for ck, e in index.items():
        for arm, sk in e["stores"].items():
            r = payload[sk]
            key = f"{e['part']}|{arm}|{e['split']}"
            c = parts[key]
            for f in ("files", "chunks", "embed_chars", "tokens_ceil", "over_inline_cap_files", "over_inline_cap_chunks", "redactions", "redacted_files", "sanitize_changed_files"):
                c[f] += r[f]
            c["stores"] += 1
            c["vec0_min_bytes"] += math.ceil(r["chunks"] / 1024) * VEC0_CHUNK_BYTES
            c["reserve_nusd"] += reserve_nusd(r["tokens_ceil"])
        qs = query_chars[ck]
        q = parts[f"{e['part']}|query|{e['split']}"]
        q["questions"] += len(qs)
        q["embed_chars"] += sum(qs)
        q["reserve_nusd"] += sum(reserve_nusd(math.ceil(x / 4)) for x in qs)
    rows = {k: dict(v) for k, v in sorted(parts.items())}
    tot = collections.Counter()
    for k, v in rows.items():
        part, arm, _ = k.split("|")
        tot[f"{part}|{arm}"] += v["reserve_nusd"]
        tot[part] += v["reserve_nusd"]
    usd = {k: round(v / NANO, 4) for k, v in sorted(tot.items())}
    out = {"rows": rows, "reserve_usd": usd, "cap_usd": CAP_USD,
           "both_parts_usd": round((tot["smoke"] + tot["primary"]) / NANO, 4),
           "basis": "list price US$ 0.15 per million tokens, 4 characters per token rounded up per call, x1.2; reservations, not bills"}
    if smoke:
        out["time_disk_from_smoke"] = smoke
    else:
        out["time_disk_from_smoke"] = None
        out["note"] = "time, calls, retries and disk need the smoke ingest, which did not run"
    return out


def _du(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def _sum(meas: list[dict], key: str) -> int:
    """Sum over the stores that recorded the field (a store finished by ingest --resume has no HTTP statuses)."""
    return sum(m[key] for m in meas if m.get(key) is not None)


def from_smoke(rep: dict, payload: dict, index: dict, smoke_root: Path, n_questions: dict, ingest_workers: int = 4,
               search_workers: int | None = None) -> dict:
    """Scales the smoke's measurements to the remaining population (part "primary" of index)."""
    ing = rep["measure"]["ingest"]
    out = {"per_arm": {}, "query": {}, "search": {}, "disk": {}, "basis": {}}
    largest_store_s = {}
    for arm in ("B", "C"):
        sm = [e["stores"][arm] for e in index.values() if e["part"] == "smoke"]
        rem = [e["stores"][arm] for e in index.values() if e["part"] == "primary"]
        chunks_s = sum(ing[sk]["chunks"] for sk in sm)
        wall_s = sum(ing[sk]["wall_s"] for sk in sm)
        meas = [ing[sk]["measure"] for sk in sm]
        calls = sum(m["calls"] for m in meas)
        reserved = sum(m["reserved_nusd"] for m in meas)
        proj_smoke = sum(reserve_nusd(payload[sk]["tokens_ceil"]) for sk in sm)
        chunks_rem = sum(payload[sk]["chunks"] for sk in rem)
        proj_rem = sum(reserve_nusd(payload[sk]["tokens_ceil"]) for sk in rem)
        disk_s = sum(_du(smoke_root / "stores" / sk) for sk in sm)
        ratio = reserved / proj_smoke if proj_smoke else None
        rate = chunks_s / wall_s
        proc_rem = chunks_rem / rate
        largest_store_s[arm] = max(payload[sk]["chunks"] for sk in rem) / rate
        out["per_arm"][arm] = {
            "smoke": {"stores": len(sm), "chunks": chunks_s, "chunks_payload": sum(payload[sk]["chunks"] for sk in sm),
                      "calls": calls, "calls_ok": _sum(meas, "calls_ok"), "calls_429": _sum(meas, "calls_429"),
                      "calls_5xx": _sum(meas, "calls_5xx"), "calls_error": _sum(meas, "calls_error"),
                      "retries": _sum(meas, "retries"), "status_not_recorded_stores": sum(1 for m in meas if m.get("retries") is None),
                      "text_chars": sum(m["text_chars"] for m in meas),
                      "reserved_usd": round(reserved / NANO, 4), "projected_reserve_usd": round(proj_smoke / NANO, 4),
                      "process_s": round(wall_s, 1), "chunks_per_process_s": round(rate, 3), "store_bytes": disk_s},
            "remaining": {"stores": len(rem), "chunks": chunks_rem, "calls": round(calls / chunks_s * chunks_rem),
                          "text_chars": round(sum(m["text_chars"] for m in meas) / chunks_s * chunks_rem),
                          "reserve_usd_upper": round(proj_rem / NANO, 4),
                          "reserve_usd_scaled": round(proj_rem * ratio / NANO, 4) if ratio else None,
                          "process_h": round(proc_rem / 3600, 2),
                          "wall_h_at_ingest_workers": round(max(proc_rem / ingest_workers, largest_store_s[arm]) / 3600, 2),
                          "largest_store_h": round(largest_store_s[arm] / 3600, 2),
                          "store_bytes": round(disk_s / chunks_s * chunks_rem)},
        }
    emb = rep["measure"]["embed"]
    q_s = n_questions["smoke"]
    q_calls = sum(m["calls"] for m in emb.values())
    q_res = sum(m["reserved_nusd"] for m in emb.values())
    out["query"] = {"smoke": {"questions": q_s, "calls": q_calls, "reserved_usd": round(q_res / NANO, 6),
                              "text_chars": sum(m["text_chars"] for m in emb.values())},
                    "remaining": {"questions": n_questions["primary"], "reserve_usd": round(q_res / q_s * n_questions["primary"] / NANO, 6)}}
    se = rep["measure"]["search"]
    n_s = rep["gates"]["search"]["searches"]
    per_search_proc_s = se["wall_s"] * se["workers"] / n_s
    n_rem = n_questions["primary"] * 5 * 2
    w = search_workers or se["workers"]
    out["search"] = {"smoke": {"searches": n_s, "wall_s": se["wall_s"], "workers": se["workers"], "search_ms_median": se["search_ms_median"],
                               "search_ms_p95": se["search_ms_p95"], "process_s_per_search": round(per_search_proc_s, 2),
                               "attempts_over_one": se["attempts_over_one"]},
                     "remaining": {"searches": n_rem, "note": "5 arms x (trace on + trace off for the parity gate), as in the smoke",
                                   "wall_h": round(n_rem * per_search_proc_s / w / 3600, 2), "workers": w}}
    rem_bytes = sum(v["remaining"]["store_bytes"] for v in out["per_arm"].values())
    sm_bytes = sum(v["smoke"]["store_bytes"] for v in out["per_arm"].values())
    largest = max(v["remaining"]["store_bytes"] / max(1, v["remaining"]["stores"]) for v in out["per_arm"].values())
    out["disk"] = {"smoke_store_bytes": sm_bytes, "remaining_store_bytes": rem_bytes,
                   "live_plus_two_preserved_copies_bytes": 3 * (sm_bytes + rem_bytes),
                   "disposable_search_copies_peak_bytes_estimate": round(w * largest * 2),
                   "note": "disposable copies: workers x (mean store size x 2, a margin for the largest stores)"}
    tot_smoke = rep["measure"].get("ledger_total", {}).get("committed_nusd")
    out["money"] = {
        "smoke_ledger_usd": round(tot_smoke / NANO, 4) if tot_smoke is not None else None,
        "remaining_usd_scaled": round(sum(v["remaining"]["reserve_usd_scaled"] or 0 for v in out["per_arm"].values()) + out["query"]["remaining"]["reserve_usd"], 4),
        "remaining_usd_upper": round(sum(v["remaining"]["reserve_usd_upper"] for v in out["per_arm"].values()) + out["query"]["remaining"]["reserve_usd"], 4),
        "cap_usd": CAP_USD,
    }
    out["basis"] = {"reservation": "ledger reservations (4 characters per token, list price, x1.2), not bills",
                    "time": "process seconds per chunk and per search measured in the smoke, divided by the workers",
                    "ingest_workers": ingest_workers}
    return out


def merge_ingest(smoke_root: Path, index: dict, ledger_lines: list[dict], wall_report: dict | None) -> dict:
    """Per smoke store: chunks and provider measurements from its ingest-report.json; wall seconds from the run that
    ingested it (wall_report = that run's smoke-report). A store finished by `ingest --resume` made no call in the
    resuming process: its calls, characters and reservations are read from the ledger (every call reserves once)."""
    out = {}
    for e in index.values():
        if e["part"] != "smoke":
            continue
        for sk in e["stores"].values():
            r = json.loads((smoke_root / "stores" / sk / "ingest-report.json").read_text())
            m = dict(r["measure"])
            if r.get("resumed"):
                lines = [x for x in ledger_lines if x.get("store_key") == sk and x.get("op") == "reserve"]
                m.update({"calls": len(lines), "text_chars": sum(x["chars"] for x in lines), "reserved_nusd": sum(x["nusd"] for x in lines),
                          "calls_ok": None, "calls_429": None, "calls_5xx": None, "calls_error": None, "retries": None,
                          "from_ledger": True, "ledger_span_s": round(lines[-1]["t"] - lines[0]["t"], 1) if lines else None})
            wall = (wall_report or {}).get("measure", {}).get("ingest", {}).get(sk, {}).get("wall_s")
            out[sk] = {"chunks": r["chunks"], "files": r["files"], "wall_s": wall if wall is not None else (m["ingest_ms"] + (m.get("vectorize_ms") or 0)) / 1000,
                       "measure": m, "resumed": bool(r.get("resumed")), "inline": r["inline"], "snapshot_bytes": r["snapshot_bytes"],
                       "chunks_per_file": r["chunks_per_file"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--queries-dir", required=True)
    ap.add_argument("--cluster-sizes", required=True)
    ap.add_argument("--smoke-measure")
    ap.add_argument("--smoke-report")
    ap.add_argument("--smoke-root")
    ap.add_argument("--ingest-workers", type=int, default=4)
    ap.add_argument("--search-workers", type=int)
    ap.add_argument("--ledger", help="ledger directory (for stores finished by ingest --resume)")
    ap.add_argument("--ingest-run-report", help="smoke-report.json of the run that ingested the stores (wall seconds)")
    ap.add_argument("--out-projection", required=True)
    ap.add_argument("--out-power", required=True)
    a = ap.parse_args()
    index = json.loads(Path(a.index).read_text())
    qc = {ck: [len(q["query"].strip()) for q in json.loads((Path(a.queries_dir) / e["queries"]).read_text())] for ck, e in index.items()}
    smoke = json.loads(Path(a.smoke_measure).read_text()) if a.smoke_measure else None
    payload = json.loads(Path(a.payload).read_text())
    proj = projection(payload, index, qc, smoke)
    if a.smoke_report:
        nq = {p: sum(len(v) for ck, v in qc.items() if index[ck]["part"] == p) for p in ("smoke", "primary")}
        rep = json.loads(Path(a.smoke_report).read_text())
        lines = [json.loads(x) for x in (Path(a.ledger) / "ledger.jsonl").read_text().splitlines()] if a.ledger else []
        rep["measure"]["ingest"] = merge_ingest(Path(a.smoke_root), index, lines,
                                                json.loads(Path(a.ingest_run_report).read_text()) if a.ingest_run_report else None)
        fs = from_smoke(rep, payload, index, Path(a.smoke_root), nq, a.ingest_workers, a.search_workers)
        for arm in ("B", "C"):
            sm = [e["stores"][arm] for e in index.values() if e["part"] == "smoke"]
            ing = rep["measure"]["ingest"]
            hist = collections.Counter()
            for sk in sm:
                for n in ing[sk]["chunks_per_file"].values():
                    hist[">20" if n > 20 else str(n)] += 1
            fs["per_arm"][arm]["smoke"]["chunks_per_file_hist"] = dict(sorted(hist.items(), key=lambda kv: (len(kv[0]), kv[0])))
            fs["per_arm"][arm]["smoke"]["missing_after_inline"] = sum(ing[sk]["inline"]["missing_after_inline"] for sk in sm)
            fs["per_arm"][arm]["smoke"]["resumed_stores"] = sum(1 for sk in sm if ing[sk]["resumed"])
        fs["ingest_per_store"] = {sk: {k: v[k] for k in ("chunks", "files", "wall_s", "resumed", "snapshot_bytes")} for sk, v in rep["measure"]["ingest"].items()}
        proj["from_smoke"] = fs
    Path(a.out_projection).write_text(json.dumps(proj, indent=1, sort_keys=True) + "\n")
    sizes = list(json.loads(Path(a.cluster_sizes).read_text()).values())
    pw = an.power_grid(sizes)
    Path(a.out_power).write_text(json.dumps(pw, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"reserve_usd": proj["reserve_usd"], "N": pw["N"], "clusters": pw["clusters"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
