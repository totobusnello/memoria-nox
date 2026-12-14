#!/usr/bin/env python3
"""Ruler v4 feasibility: which strata real searches put in front of the agent (exposure, not demand).

Reads `search_telemetry.top_chunk_ids` (internal ids, written since 2026-08-28; the query text is NOT read: the
column list below never names it, rule 12 of CLAUDE.md) for the non-probe surfaces (`mcp:*`, `cli:*`, `answer:*`) and
maps each id to its stratum on the SAME frozen copy. Ids that no longer resolve (re-ingest) are counted as dead.

Output: counts per surface and per stratum, top-1 and top-10, and the share of dead ids. No id, hash or text is
printed. Opened with `mode=ro&immutable=1`.

Usage: exposure_counts.py <frozen-copy.db> > exposure.json
"""
import collections, json, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # runs under `python3 -I` too
from feasibility_counts import STRATA, assert_aggregate_only, kind_of, stratum_of

SURFACES = ("mcp:", "cli:", "answer:")


def main():
    con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro&immutable=1", uri=True)
    strat = {cid: stratum_of(kind_of(sf, sec, ct))
             for cid, sf, sec, ct in con.execute("SELECT id, source_file, section, chunk_type FROM chunks")}
    rows = con.execute("SELECT requesting_agent, ts, top_chunk_ids FROM search_telemetry "
                       "WHERE top_chunk_ids IS NOT NULL AND length(top_chunk_ids) > 2").fetchall()
    con.close()
    out = {"surfaces": {}}
    for prefix in SURFACES:
        sel = [r for r in rows if (r[0] or "").startswith(prefix)]
        top1, top10 = collections.Counter(), collections.Counter()
        dead = total = 0
        for _, _, ids in sel:
            try:
                lst = [int(x) for x in json.loads(ids)][:10]
            except (ValueError, TypeError):
                lst = []
            for rank, cid in enumerate(lst):
                total += 1
                s = strat.get(cid)
                if s is None:
                    dead += 1
                    continue
                top10[s] += 1
                if rank == 0:
                    top1[s] += 1
        key = prefix.rstrip(":")
        out["surfaces"][key] = {
            "searches": len(sel),
            "first_ts": min((r[1] for r in sel), default=None),
            "last_ts": max((r[1] for r in sel), default=None),
            "ids_total": total, "ids_dead": dead,
            "top1_by_stratum": {s: top1.get(s, 0) for s in STRATA},
            "top10_by_stratum": {s: top10.get(s, 0) for s in STRATA},
        }
    for k, v in out["surfaces"].items():          # timestamps: keep only the date-time digits
        for f in ("first_ts", "last_ts"):
            if v[f]:
                v[f] = v[f].replace(" ", "T")
    assert_aggregate_only(out)
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
