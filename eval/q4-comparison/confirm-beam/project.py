"""Cost projection (PROTOCOL.md §7) and power grid (§5) of the BEAM confirmation study.

  python3 project.py --payload PAYLOAD.json --index INDEX.json --queries-dir DIR --cluster-sizes FILE
                     [--smoke-measure SMOKE.json] --out-projection FILE --out-power FILE
      Money: per part (smoke, remaining population) and per arm store (B, C) and split, the reservation the
      ledger would make for the payloads measured locally by measure_payload.mjs (one embedding call per chunk,
      ceil(chars/4) tokens x US$ 0.15/M x 1.2, the per-call rounding of the inline path, an upper bound for
      the batched vectorize path) plus one query embedding per eligible question. Time and disk: from the smoke
      measurements when given; otherwise reported as not measured, with the disk lower bound of the vec0
      allocation (chunks of 1,024 vectors of 3,072 float32 = 12,582,912 bytes per store and table chunk).
      Power: analyze.power_grid on the primary manifest's cluster sizes.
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--queries-dir", required=True)
    ap.add_argument("--cluster-sizes", required=True)
    ap.add_argument("--smoke-measure")
    ap.add_argument("--out-projection", required=True)
    ap.add_argument("--out-power", required=True)
    a = ap.parse_args()
    index = json.loads(Path(a.index).read_text())
    qc = {ck: [len(q["query"].strip()) for q in json.loads((Path(a.queries_dir) / e["queries"]).read_text())] for ck, e in index.items()}
    smoke = json.loads(Path(a.smoke_measure).read_text()) if a.smoke_measure else None
    proj = projection(json.loads(Path(a.payload).read_text()), index, qc, smoke)
    Path(a.out_projection).write_text(json.dumps(proj, indent=1, sort_keys=True) + "\n")
    sizes = list(json.loads(Path(a.cluster_sizes).read_text()).values())
    pw = an.power_grid(sizes)
    Path(a.out_power).write_text(json.dumps(pw, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"reserve_usd": proj["reserve_usd"], "N": pw["N"], "clusters": pw["clusters"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
