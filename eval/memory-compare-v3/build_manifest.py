#!/usr/bin/env python3
"""Build the v3 test manifest (PROTOCOL.md §2). Reads question text only to match and hash it; writes none.

usage: build_manifest.py --data DIR --dev dev-inspected.json --out manifest.json
DIR holds the MemBench files of revision REVISION, under their base names.
"""
import argparse, collections, hashlib, json, pathlib

REVISION = "dac5304b3d470ffec847e4a6e90b2a7efee93314"
SHORT = "FirstAgentDataLowLevel_multiple_0.json"
SHORT_SHA = "230db3d72db4dd75f8dd9d0ff81fdb31171ede0721db6ee4b18a171560beee34"
CATEGORIES = ("simple", "conditional", "comparative", "aggregative", "post_processing", "knowledge_update", "noisy")
SAMPLE = 200


def traverse(doc):
    """Histories in file order; the position is the stable id and the index used by dev-inspected.json."""
    out = []
    for category, groups in doc.items():
        for group, histories in groups.items():
            out += [(category, group, h) for h in histories]
    return out


def key(history):
    return history["tid"], history["QA"]["question"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def allocate(counts, total):
    """Largest remainder; ties go to the earlier category."""
    whole = sum(counts.values())
    quota = {c: total * n // whole for c, n in counts.items()}
    order = sorted(counts, key=lambda c: (-(total * counts[c] % whole), list(counts).index(c)))
    for c in order[: total - sum(quota.values())]:
        quota[c] += 1
    return quota


def build(short, opened_files, sample=SAMPLE):
    opened = {}
    for name, (items, positions) in opened_files.items():
        for p in positions:
            opened[key(items[p][2])] = f"{name}#{p}"
    seen_messages = {sha(json.dumps(h["message_list"], sort_keys=True)) for c, g, h in short if key(h) in opened}
    matches = collections.Counter(key(h) for _, _, h in short if key(h) in opened)
    # the question text of an opened item also excludes, whatever the tid (owner, 2026-12-30)
    opened_questions = {}
    for (_, question), item in opened.items():
        opened_questions.setdefault(sha(question), item)
    opened_tids = {tid for tid, _ in opened}
    retained, excluded = [], []
    for i, (category, group, h) in enumerate(short):
        row = {"id": i, "tid": h["tid"], "category": category, "group": group,
               "question_sha256": sha(h["QA"]["question"])}
        if category not in CATEGORIES:
            excluded.append({**row, "reason": "category"})
        elif key(h) in opened:
            excluded.append({**row, "reason": "opened", "opened_item": opened[key(h)]})
        elif row["question_sha256"] in opened_questions:
            excluded.append({**row, "reason": "opened_question",
                             "opened_item": opened_questions[row["question_sha256"]]})
        else:
            row["gold"] = h["QA"]["target_step_id"]
            row["turns"] = len(h["message_list"])
            row["shares_messages_with_opened"] = sha(json.dumps(h["message_list"], sort_keys=True)) in seen_messages
            retained.append(row)
    counts = {c: n for c in CATEGORIES if (n := sum(r["category"] == c for r in retained))}
    quota = allocate(counts, sample)
    text = {i: h["QA"]["question"] for i, (_, _, h) in enumerate(short)}
    chosen = []
    for c, n in quota.items():
        rows = sorted((r for r in retained if r["category"] == c),
                      key=lambda r: sha(f"v3|{c}|{r['tid']}|{text[r['id']]}"))
        chosen += [r["id"] for r in rows[:n]]
    flow = {"histories_in_file": len(short),
            "excluded": dict(collections.Counter(e["reason"] for e in excluded)),
            "retained": len(retained), "retained_by_category": counts,
            "opened_items": len(opened),
            "opened_matched_once": sum(v == 1 for v in matches.values()),
            "opened_matched_many": sum(v > 1 for v in matches.values()),
            "opened_unmatched": len(opened) - len(matches),
            "retained_sharing_messages_with_opened": sum(r["shares_messages_with_opened"] for r in retained),
            # declared, not excluded: same user (`tid`) as an opened item
            "retained_sharing_tid_with_opened": sum(r["tid"] in opened_tids for r in retained),
            "retained_clusters": len({r["tid"] for r in retained}),
            "retained_turns": sum(r["turns"] for r in retained),
            "sample_turns": sum(r["turns"] for r in retained if r["id"] in set(chosen))}
    return {"flow": flow, "sample_quota": quota, "sample_ids": sorted(chosen),
            "retained": retained, "excluded": excluded}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=pathlib.Path)
    ap.add_argument("--dev", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    a = ap.parse_args()

    def load(name, digest):
        raw = (a.data / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise SystemExit(f"{name}: sha256 differs from the pinned one")
        return traverse(json.loads(raw))

    dev = json.loads(a.dev.read_text())["membench"]
    opened_files = {pathlib.Path(p).name: (load(pathlib.Path(p).name, m["file_sha256"]), m["opened"])
                    for p, m in dev.items()}
    manifest = build(load(SHORT, SHORT_SHA), opened_files)
    manifest = {"revision": REVISION, "source_sha256": SHORT_SHA,
                "dev_inspected_sha256": hashlib.sha256(a.dev.read_bytes()).hexdigest(), **manifest}
    a.out.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(json.dumps(manifest["flow"], indent=1))


if __name__ == "__main__":
    main()
