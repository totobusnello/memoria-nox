"""Store preparation of the BEAM confirmation study (research host).

  python3 prepare.py --raw DIR --parse PARSE.json --manifest MANIFEST.json --part smoke|primary|all
                     --root ROOT --seed-file FILE --pkg PKG
      For each conversation of the part (all = smoke + primary), writes ROOT/stores/<key>/ (B and C, see
      stores.py), ROOT/scorer/<store key>.json (outside the stores: message ids, layouts, gold) and
      ROOT/queries/<conversation store key pair>.json (question key + text only), plus ROOT/index.json
      (conversation -> store keys, split, part; never read by an arm). The seed of the opaque keys is read
      from FILE, or created there (secrets.token_hex) on first use; FILE stays outside the repository.
      Eligible content is the pinned package's redact() of the sanitized, line-normalized content (§12
      Amendment 1); the redaction gate runs on every written store and ROOT/redaction-gate.json holds its
      outcome and the counts per split and arm. Exit 6 when the gate finds any mismatch (stop for review).
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
from pathlib import Path

import beam_core as bc
import redaction as rd
import stores as st

EXIT_REDACTION = 6


def get_seed(path: Path) -> str:
    if path.exists():
        return path.read_text().strip()
    s = secrets.token_hex(16)
    path.write_text(s + "\n")
    return s


def prepare_conversation(root: Path, seed: str, split: str, r: dict, eligible: set, gold: dict, part: str,
                         redactor) -> dict:
    """Writes the B and C stores, their scorer tables and the query file of one conversation row, and runs
    the Amendment 1 redaction gate on them (entry["redaction_gate"])."""
    ck = f"{split}:{r['conversation_id']}"
    stream = bc.canonical_stream(r["chat"], redactor)
    texts = {}
    for qtype, lst in bc.probing(r).items():
        for i, q in enumerate(lst):
            texts[f"{ck}:{qtype}:{i}"] = q["question"]
    qs = [{"qkey": st.qkey(seed, qid), "qid": qid, "split": split, "type": gold[qid]["type"], "gold_pos": gold[qid]["gold_pos"]}
          for qid in sorted(eligible) if qid.startswith(ck + ":")]
    entry = {"split": split, "part": part, "stores": {}, "questions": len(qs)}
    tables, ftexts = {}, {}
    for arm in ("B", "C"):
        store = st.build_store(stream, arm, seed, ck)
        d = st.write_store(root, store)
        tab = st.scorer_table(stream, store, qs)
        (root / "scorer").mkdir(parents=True, exist_ok=True)
        (root / "scorer" / f"{store['store_key']}.json").write_text(json.dumps(tab, sort_keys=True))
        entry["stores"][arm] = store["store_key"]
        tables[arm] = tab
        ftexts[arm] = {k: (d / "ws" / "corpus" / f"{k}.md").read_text(encoding="utf-8") for k in (f["key"] for f in store["files"])}
    entry["redaction_gate"] = rd.gate(tables, ftexts, redactor)
    (root / "queries").mkdir(parents=True, exist_ok=True)
    qfile = root / "queries" / f"{bc.opaque_key(seed, 'queries', ck)}.json"
    qfile.write_text(json.dumps(st.query_inputs(qs, texts), ensure_ascii=False))
    entry["queries"] = qfile.name
    return entry


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--parse", required=True)
    ap.add_argument("--manifest", required=True, help="the manifest directory of manifest.py")
    ap.add_argument("--part", required=True, choices=("smoke", "primary", "all"))
    ap.add_argument("--root", required=True)
    ap.add_argument("--seed-file", required=True)
    ap.add_argument("--pkg", required=True, help="the pinned nox-mem 3.11.6 package (its redact(), §12 Amendment 1)")
    a = ap.parse_args()
    redactor = rd.PackageRedactor(a.pkg)
    if redactor.version != "3.11.6":
        print(f"package is {redactor.version}, the protocol pins 3.11.6", file=sys.stderr)
        return 2
    root = Path(a.root)
    seed = get_seed(Path(a.seed_file))
    parse = json.loads(Path(a.parse).read_text())
    mdir = Path(a.manifest)
    rows = []
    for name in (("smoke",) if a.part == "smoke" else ("primary",) if a.part == "primary" else ("smoke", "primary")):
        rows += json.loads((mdir / f"{name}-manifest.json").read_text())["rows"]
    convs = sorted({r["conversation"] for r in rows}, key=lambda x: (bc.SPLITS.index(x.split(":")[0]), int(x.split(":")[1])))
    part_of = {r["conversation"]: r["part"] for r in rows}
    eligible = {r["qid"] for r in rows if r["status"] == "eligible"}
    gold = {q["qid"]: q for q in parse["questions"]}
    by_split = {}
    for c in convs:
        by_split.setdefault(c.split(":")[0], set()).add(c.split(":")[1])
    index = {}
    for s in bc.SPLITS:
        if s not in by_split:
            continue
        for r in bc.load_split(Path(a.raw) / bc.SPLIT_FILES[s]):
            cid = str(r["conversation_id"])
            if cid not in by_split[s]:
                continue
            ck = f"{s}:{cid}"
            index[ck] = prepare_conversation(root, seed, s, r, eligible, gold, part_of[ck], redactor)
    gate = {ck: index[ck].pop("redaction_gate") for ck in index}
    rep = redaction_report(gate, index)
    (root / "redaction-gate.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    (root / "index.json").write_text(json.dumps(index, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"conversations": len(index), "questions": sum(e["questions"] for e in index.values()),
                      "redaction_gate": rep["pass"]}))
    return 0 if rep["pass"] else EXIT_REDACTION


def redaction_report(gate: dict, index: dict) -> dict:
    """Gate outcome and counts of redacted messages and markers per split and arm (ids and counts only)."""
    per = {}
    for ck, g in gate.items():
        key = f"{index[ck]['part']}|{index[ck]['split']}"
        c = per.setdefault(key, {"conversations": 0, "conversations_with_redaction": 0, "messages": 0, "redacted_messages": 0,
                                 "markers_in_messages": 0, "C": {"files": 0, "redacted_files": 0, "markers": 0},
                                 "B": {"files": 0, "redacted_files": 0, "markers": 0}, "kinds_C": {}, "kinds_B": {}})
        gc = g["counts"]
        c["conversations"] += 1
        c["conversations_with_redaction"] += 1 if gc["redacted_messages"] else 0
        for k in ("messages", "redacted_messages", "markers_in_messages"):
            c[k] += gc[k]
        for arm in ("B", "C"):
            for k in ("files", "redacted_files", "markers"):
                c[arm][k] += gc[arm][k]
            for kind, n in gc[f"kinds_{arm}"].items():
                c[f"kinds_{arm}"][kind] = c[f"kinds_{arm}"].get(kind, 0) + n
    failures = {ck: g["mismatches"] for ck, g in gate.items() if not g["pass"]}
    return {"pass": not failures, "failures": failures, "per_part_split": dict(sorted(per.items()))}


if __name__ == "__main__":
    sys.exit(main())
