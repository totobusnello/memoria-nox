"""Manifests of the BEAM confirmation study (PROTOCOL.md §2 consequences, §6 smoke draw, §5 cluster sizes).

  python3 manifest.py --parse PARSE.json --audit AUDIT.json --out DIR
      Applies, in order: conversation removals of the audit (external reuse, family non-representatives),
      the smoke draw over the kept conversations (2 per split, gates.smoke_draw), then question exclusions
      (parse reasons and audit reasons). Writes DIR/smoke-manifest.json and DIR/primary-manifest.json (ids,
      types, statuses and counts only) and DIR/cluster-sizes.json. The `build_status` is "blocked_for_review"
      while the parse gate has questions in review (§2: the manifest build stops before any search); the
      draw itself depends only on the conversations kept by the audit.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import beam_core as bc
import gates as gt


def build(parse: dict, audit: dict) -> dict:
    removed = audit["conversations_removed"]
    convs = collections.OrderedDict()
    for q in parse["questions"]:
        convs.setdefault(f"{q['split']}:{q['conversation']}", None)
    all_convs = {s: sorted({q["conversation"] for q in parse["questions"] if q["split"] == s}, key=int) for s in bc.SPLITS}
    kept = {s: [c for c in all_convs[s] if f"{s}:{c}" not in removed] for s in bc.SPLITS}
    draw = gt.smoke_draw(kept)
    smoke = {f"{s}:{c}" for s in bc.SPLITS for c in draw[s]}
    qx = audit["questions_excluded"]
    rows = []
    for q in parse["questions"]:
        ck = f"{q['split']}:{q['conversation']}"
        status = q["status"]
        if ck in removed:
            status = removed[ck]
        elif status == "eligible" and q["qid"] in qx:
            status = qx[q["qid"]]
        part = "smoke" if ck in smoke else ("removed" if ck in removed else "primary")
        rows.append({"qid": q["qid"], "conversation": ck, "split": q["split"], "type": q["type"], "status": status, "part": part,
                     "n_gold": len(q.get("gold", [])) if "gold" in q else None})
    def counts(part):
        c = collections.Counter()
        for r in rows:
            if r["part"] == part:
                c[f"{r['split']}|{r['type']}|{r['status']}"] += 1
        return dict(sorted(c.items()))
    sizes = collections.Counter(r["conversation"] for r in rows if r["part"] == "primary" and r["status"] == "eligible")
    primary_convs = [f"{s}:{c}" for s in bc.SPLITS for c in kept[s] if f"{s}:{c}" not in smoke]
    review = [r["qid"] for r in parse["review"]]
    return {
        "build_status": "blocked_for_review" if review else "ready",
        "review": review,
        "draw": draw,
        "smoke_conversations": sorted(smoke, key=lambda x: (bc.SPLITS.index(x.split(":")[0]), int(x.split(":")[1]))),
        "conversations_removed": removed,
        "primary_conversations": primary_convs,
        "primary_conversations_by_split": {s: sum(1 for c in primary_convs if c.startswith(s + ":")) for s in bc.SPLITS},
        "rows": rows,
        "counts": {"smoke": counts("smoke"), "primary": counts("primary"), "removed": counts("removed")},
        "eligible": {p: sum(1 for r in rows if r["part"] == p and r["status"] == "eligible") for p in ("smoke", "primary")},
        "cluster_sizes": {c: sizes.get(c, 0) for c in primary_convs},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parse", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m = build(json.loads(Path(a.parse).read_text()), json.loads(Path(a.audit).read_text()))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    smoke = {k: m[k] for k in ("build_status", "review", "draw", "smoke_conversations")}
    smoke["rows"] = [r for r in m["rows"] if r["part"] == "smoke"]
    smoke["counts"] = m["counts"]["smoke"]
    (out / "smoke-manifest.json").write_text(json.dumps(smoke, indent=1, sort_keys=True) + "\n")
    prim = {k: m[k] for k in ("build_status", "review", "conversations_removed", "primary_conversations", "primary_conversations_by_split", "eligible")}
    prim["rows"] = [r for r in m["rows"] if r["part"] == "primary"]
    prim["counts"] = m["counts"]["primary"]
    prim["removed_counts"] = m["counts"]["removed"]
    (out / "primary-manifest.json").write_text(json.dumps(prim, indent=1, sort_keys=True) + "\n")
    (out / "cluster-sizes.json").write_text(json.dumps(m["cluster_sizes"], indent=1) + "\n")
    print(json.dumps({"build_status": m["build_status"], "draw": m["draw"], "eligible": m["eligible"],
                      "primary_by_split": m["primary_conversations_by_split"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
