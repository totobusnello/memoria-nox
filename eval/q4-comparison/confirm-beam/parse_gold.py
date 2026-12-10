"""Parse gate of the BEAM confirmation study (PROTOCOL.md §2 "Questions", §6 "parse gate").

  python3 parse_gold.py --raw DIR --out FILE
      DIR holds the pinned parquet files (download.py). Writes FILE (JSON): per question its split,
      conversation, outer type, distinct gold ids and either `eligible` or an exclusion reason; counts by
      reason, split and type; and the `review` list. Exit 0 when nothing needs review; exit 5 when any
      `source_chat_ids` has an unknown shape or key (the manifest build stops for review before any
      search, §2); exit 2 on a structural failure of the data (duplicate conversation id, wrong count).

The questions are the probing questions of each conversation minus the `abstention` ones. Order of the
exclusion reasons, all before any search: empty_gold, missing_gold_id, ambiguous_gold_id,
empty_gold_content. The text of conversations never leaves the host: FILE holds ids, types and counts.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import beam_core as bc

EXIT_REVIEW = 5


def parse_conversation(split: str, row: dict) -> tuple[list[dict], list[dict], dict]:
    """Returns (questions, review items, stream counts) for one conversation row."""
    stream = bc.canonical_stream(row["chat"])
    by_id = collections.defaultdict(list)
    for m in stream.messages:
        by_id[m.msg_id].append(m)
    conv = str(row["conversation_id"])
    qs, review = [], []
    for qtype, lst in bc.probing(row).items():
        if qtype == "abstention":
            continue
        for i, q in enumerate(lst):
            rec = {"split": split, "conversation": conv, "type": qtype, "qi": i, "qid": f"{split}:{conv}:{qtype}:{i}"}
            try:
                ids = bc.distinct(bc.parse_gold(q.get("source_chat_ids", bc.ABSENT)))
            except bc.UnknownShape as e:
                rec["status"] = "review"
                rec["reason"] = str(e)
                review.append(rec)
                qs.append(rec)
                continue
            rec["gold"] = ids
            if not ids:
                rec["status"] = "empty_gold"
            elif any(len(by_id.get(g, [])) == 0 for g in ids):
                rec["status"] = "missing_gold_id"
            elif any(len(by_id[g]) > 1 for g in ids):
                rec["status"] = "ambiguous_gold_id"
            elif any(by_id[g][0].content == "" for g in ids):
                rec["status"] = "empty_gold_content"
            else:
                rec["status"] = "eligible"
                rec["gold_pos"] = [by_id[g][0].pos for g in ids]
            qs.append(rec)
    return qs, review, stream.counts


def parse_rows(rows_by_split: dict[str, list[dict]]) -> dict:
    questions, review, streams, structural = [], [], {}, []
    for split in bc.SPLITS:
        rows = rows_by_split[split]
        ids = [str(r["conversation_id"]) for r in rows]
        if len(set(ids)) != len(ids):
            structural.append(f"{split}: duplicate conversation ids")
        if len(rows) != bc.EXPECTED_CONVERSATIONS[split]:
            structural.append(f"{split}: {len(rows)} conversations, protocol says {bc.EXPECTED_CONVERSATIONS[split]}")
        for r in rows:
            qs, rv, counts = parse_conversation(split, r)
            questions.extend(qs)
            review.extend(rv)
            streams[f"{split}:{r['conversation_id']}"] = counts
    by_reason = collections.Counter(q["status"] for q in questions)
    by_split_reason = collections.Counter(f"{q['split']}|{q['status']}" for q in questions)
    by_type_reason = collections.Counter(f"{q['type']}|{q['status']}" for q in questions)
    totals = collections.Counter()
    for c in streams.values():
        totals.update({k: v for k, v in c.items()})
    return {
        "questions": questions,
        "counts": {"by_status": dict(sorted(by_reason.items())), "by_split_status": dict(sorted(by_split_reason.items())),
                   "by_type_status": dict(sorted(by_type_reason.items())), "questions": len(questions)},
        "stream_counts": {"total": dict(sorted(totals.items())), "per_conversation": streams},
        "review": [{k: q[k] for k in ("qid", "split", "conversation", "type", "reason")} for q in review],
        "structural": structural,
        "decision": "structural_failure" if structural else ("stop_for_review" if review else "pass"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw = Path(a.raw)
    rows = {s: bc.load_split(raw / bc.SPLIT_FILES[s]) for s in bc.SPLITS}
    res = parse_rows(rows)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"decision": res["decision"], **res["counts"]["by_status"], "review": len(res["review"])}))
    if res["structural"]:
        return 2
    return EXIT_REVIEW if res["review"] else 0


if __name__ == "__main__":
    sys.exit(main())
