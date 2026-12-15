"""Independence audit of the BEAM confirmation study (PROTOCOL.md §2, before the smoke).

  python3 audit.py --raw DIR --parse PARSE.json --rc5-cache DIR --oracle FILE --lme-s FILE --out FILE
      DIR: the pinned BEAM parquet files; PARSE.json: parse_gold.py output (gold ids per question);
      --rc5-cache: the rc5 input directory (locomo.jsonl, queries-rc4-all.jsonl); --oracle: the
      longmemeval_oracle.json the rc5 LongMemEval corpus was built from; --lme-s: longmemeval_s_cleaned.json.
      Writes FILE: input hashes, match counts by pair kind, excluded questions and conversations with
      reasons, BEAM families (connected components) and their representatives. Ids and counts only.

Match (§2): after normalize(), two texts match if (a) the sha256 of the normalized texts are equal,
(b) the shorter one's word 8-gram set is >= 80% contained in the longer one's, (c) the Jaccard of the two
8-gram sets is >= 0.5, or (d) for texts under eight words, exact normalized equality ((d) is (a) for them).
"Shorter" = the text with fewer distinct 8-grams. A conversation pair matches if >= 20% of the shorter
one's messages (by message count) match some message of the other.

Candidate generation is exact: any pair satisfying (b) or (c) shares at least ceil(0.5*|A|) grams of the
shorter set A (Jaccard >= 0.5 implies |A∩B| >= 0.5|B| >= 0.5|A|), so by pigeonhole it shares one of A's
first |A| - ceil(0.5|A|) + 1 grams in any fixed order; those are probed against the full index (rarest
first) and every candidate is verified on the full sets.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

import beam_core as bc

N = 8
CONTAIN = 0.8
JACCARD = 0.5
CONV_SHARE = 0.2


def gram_hashes(norm: str) -> np.ndarray:
    w = bc.words(norm)
    if len(w) < N:
        return np.zeros(0, dtype=np.uint64)
    hs = {int.from_bytes(hashlib.blake2b(" ".join(w[i:i + N]).encode("utf-8"), digest_size=8).digest(), "little")
          for i in range(len(w) - N + 1)}
    return np.array(sorted(hs), dtype=np.uint64)


class Corpus:
    """Unique normalized texts (nodes) with their occurrences."""

    def __init__(self):
        self.node_of: dict[str, int] = {}
        self.norms: list[str] = []
        self.occ: list[list[tuple]] = []  # occurrence = (kind, owner, extra)

    def add(self, text: str, occ: tuple) -> int:
        n = bc.normalize(text)
        i = self.node_of.get(n)
        if i is None:
            i = len(self.norms)
            self.node_of[n] = i
            self.norms.append(n)
            self.occ.append([])
        self.occ[i].append(occ)
        return i


def node_matches(norms: list[str], want_pair) -> set[tuple[int, int]]:
    """Matching node pairs (i < j) by (b) or (c); (a)/(d) are node identity. want_pair(i, j) filters
    pairs by occurrence kind before verification."""
    grams = [gram_hashes(n) for n in norms]
    sizes = np.array([len(g) for g in grams])
    owners = np.concatenate([np.full(len(g), i, dtype=np.int64) for i, g in enumerate(grams)]) if grams else np.zeros(0, np.int64)
    allg = np.concatenate(grams) if grams else np.zeros(0, np.uint64)
    order = np.argsort(allg, kind="stable")
    sg, so = allg[order], owners[order]
    uniq, start, df = np.unique(sg, return_index=True, return_counts=True)
    pairs: set[tuple[int, int]] = set()
    for i, g in enumerate(grams):
        a = len(g)
        if a == 0:
            continue
        need = math.ceil(JACCARD * a)
        pref_len = a - need + 1
        pos = np.searchsorted(uniq, g)
        f = df[pos]
        pref = pos[np.lexsort((g, f))[:pref_len]]
        cands = set()
        for p in pref:
            if df[p] == 1:
                continue
            for j in so[start[p]:start[p] + df[p]]:
                j = int(j)
                if j != i and sizes[j] >= a:
                    cands.add(j)
        for j in cands:
            key = (min(i, j), max(i, j))
            if key in pairs or not want_pair(i, j):
                continue
            b = grams[j]
            inter = len(np.intersect1d(g, b, assume_unique=True))
            small = min(a, len(b))
            if inter / small >= CONTAIN or inter / (a + len(b) - inter) >= JACCARD:
                pairs.add(key)
    return pairs


def components(nodes: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    parent = {n: n for n in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    groups = collections.defaultdict(list)
    for n in nodes:
        groups[find(n)].append(n)
    return list(groups.values())


def conv_sort_key(c: str):
    s, i = c.split(":")
    return (bc.SPLITS.index(s), int(i))


def run_audit(beam: dict, external: dict) -> dict:
    """beam: {conv key "split:id": {"messages": [text...], "questions": {qid: text}, "gold": {qid: [pos...]}}}
    external: {"questions": [(source, qid, text)], "conversations": {conv key: [(text, is_evidence)]}}."""
    C = Corpus()
    for ck, d in beam.items():
        for p, t in enumerate(d["messages"]):
            C.add(t, ("bm", ck, p))
        for qid, t in d["questions"].items():
            C.add(t, ("bq", ck, qid))
    for src, qid, t in external["questions"]:
        C.add(t, ("xq", src, qid))
    for ck, turns in external["conversations"].items():
        for p, (t, ev) in enumerate(turns):
            C.add(t, ("xt", ck, p, ev))

    kinds = [frozenset(o[0] for o in occ) for occ in C.occ]
    beam_convs = [frozenset(o[1] for o in occ if o[0] == "bm") for occ in C.occ]
    useful = {("bm", "bm"), ("bm", "xt"), ("bm", "xq"), ("bq", "xq"), ("bq", "xt")}

    def want(i, j):
        for x in kinds[i]:
            for y in kinds[j]:
                if (x, y) in useful or (y, x) in useful:
                    if x == y == "bm" and beam_convs[i] == beam_convs[j] and len(beam_convs[i]) == 1:
                        continue  # same single conversation: irrelevant for families
                    return True
        return False

    pairs = node_matches(C.norms, want)
    nbr = collections.defaultdict(set)
    for i, j in pairs:
        nbr[i].add(j)
        nbr[j].add(i)

    def matched_occ(i):
        """Occurrences matching node i: its own node's other occurrences (equality) and neighbours'."""
        out = list(C.occ[i])
        for j in nbr[i]:
            out.extend(C.occ[j])
        return out

    # per BEAM message: the set of other conversations (BEAM or external) holding a matching message
    msg_hits: dict[str, list[set]] = {ck: [set() for _ in d["messages"]] for ck, d in beam.items()}
    ext_hits: dict[str, list[set]] = {ck: [set() for _ in t] for ck, t in external["conversations"].items()}
    gold_ev_hits: dict[tuple, bool] = {}
    for i, occ in enumerate(C.occ):
        mo = None
        for o in occ:
            if o[0] == "bm":
                mo = mo if mo is not None else matched_occ(i)
                ck, p = o[1], o[2]
                for x in mo:
                    if x[0] == "bm" and x[1] != ck:
                        msg_hits[ck][p].add(("beam", x[1]))
                    elif x[0] == "xt":
                        msg_hits[ck][p].add(("ext", x[1]))
                        if x[3]:
                            gold_ev_hits[(ck, p)] = True
            elif o[0] == "xt":
                mo = mo if mo is not None else matched_occ(i)
                for x in mo:
                    if x[0] == "bm":
                        ext_hits[o[1]][o[2]].add(x[1])

    # conversation pairs
    def share(hits_lists, other):
        return sum(1 for h in hits_lists if other in h)

    beam_pairs, ext_reuse = [], collections.defaultdict(list)
    convs = sorted(beam, key=conv_sort_key)
    cand_beam = collections.defaultdict(set)
    for ck in convs:
        for h in msg_hits[ck]:
            for kind, other in h:
                if kind == "beam":
                    cand_beam[ck].add(other)
    for a in convs:
        for b in sorted(cand_beam[a], key=conv_sort_key):
            if conv_sort_key(b) <= conv_sort_key(a):
                continue
            na, nb = len(beam[a]["messages"]), len(beam[b]["messages"])
            if na <= nb:
                frac = share(msg_hits[a], ("beam", b)) / na
            else:
                frac = share(msg_hits[b], ("beam", a)) / nb
            if na == nb:
                frac = max(share(msg_hits[a], ("beam", b)) / na, share(msg_hits[b], ("beam", a)) / nb)
            if frac >= CONV_SHARE:
                beam_pairs.append((a, b, round(frac, 4)))
    cand_ext = collections.defaultdict(set)
    for ck in convs:
        for h in msg_hits[ck]:
            for kind, other in h:
                if kind == "ext":
                    cand_ext[ck].add(other)
    for a in convs:
        for x in sorted(cand_ext[a]):
            na, nx = len(beam[a]["messages"]), len(external["conversations"][x])
            fa = share(msg_hits[a], ("ext", x)) / na
            fx = sum(1 for h in ext_hits[x] if a in h) / nx
            frac = fa if na < nx else fx if nx < na else max(fa, fx)
            if frac >= CONV_SHARE:
                ext_reuse[a].append((x, round(frac, 4)))

    # questions
    q_excl = {}
    q_desc = collections.Counter()
    for ck, d in beam.items():
        for qid, t in d["questions"].items():
            i = C.node_of[bc.normalize(t)]
            mo = matched_occ(i)
            if any(x[0] == "xq" for x in mo):
                q_excl[qid] = "external_question_match"
            elif any(x[0] == "xt" for x in mo):
                q_desc["question_matches_external_evidence_text"] += 1
            for p in d["gold"].get(qid, []):
                if gold_ev_hits.get((ck, p)) and qid not in q_excl:
                    q_excl[qid] = "external_evidence_match"
                gi = C.node_of[bc.normalize(d["messages"][p])]
                if any(x[0] == "xq" for x in matched_occ(gi)):
                    q_desc["gold_message_matches_external_question"] += 1

    fams = components(convs, [(a, b) for a, b, _ in beam_pairs])
    fams = [sorted(f, key=conv_sort_key) for f in fams]
    fams.sort(key=lambda f: conv_sort_key(f[0]))
    removed = {}
    for ck in convs:
        if ext_reuse.get(ck):
            removed[ck] = "external_conversation_reuse"
    for f in fams:
        for ck in f[1:]:
            removed.setdefault(ck, "family_non_representative")
    pair_kinds = collections.Counter()
    for i, j in pairs:
        for x in kinds[i]:
            for y in kinds[j]:
                pair_kinds["-".join(sorted((x, y)))] += 1
    eq_kinds = collections.Counter()
    for i, occ in enumerate(C.occ):
        ks = collections.Counter(o[0] for o in occ)
        for k, v in ks.items():
            if v > 1:
                eq_kinds[f"{k}-{k}"] += 1
        kl = sorted(ks)
        for a in range(len(kl)):
            for b in range(a + 1, len(kl)):
                eq_kinds[f"{kl[a]}-{kl[b]}"] += 1
    return {
        "nodes": len(C.norms),
        "near_match_node_pairs_by_kind": dict(sorted(pair_kinds.items())),
        "equal_text_nodes_by_kind": dict(sorted(eq_kinds.items())),
        "beam_conversation_pairs": [{"a": a, "b": b, "share": s} for a, b, s in beam_pairs],
        "external_reuse": {ck: [{"external": x, "share": s} for x, s in v] for ck, v in sorted(ext_reuse.items())},
        "families": [{"members": f, "representative": f[0]} for f in fams if len(f) > 1],
        "families_count": len(fams),
        "conversations_removed": dict(sorted(removed.items(), key=lambda kv: conv_sort_key(kv[0]))),
        "questions_excluded": dict(sorted(q_excl.items())),
        "questions_excluded_counts": dict(collections.Counter(q_excl.values())),
        "descriptive": dict(q_desc),
        "kept_conversations": [ck for ck in convs if ck not in removed],
    }


# ---------------------------------------------------------------------------------------------------
# loaders


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_beam(raw: Path, parse: dict) -> dict:
    gold = collections.defaultdict(dict)
    qtext = {}
    for q in parse["questions"]:
        ck = f"{q['split']}:{q['conversation']}"
        if "gold_pos" in q:
            gold[ck][q["qid"]] = q["gold_pos"]
    out = {}
    for s in bc.SPLITS:
        for r in bc.load_split(raw / bc.SPLIT_FILES[s]):
            ck = f"{s}:{r['conversation_id']}"
            st = bc.canonical_stream(r["chat"])
            qs = {}
            for qtype, lst in bc.probing(r).items():
                if qtype == "abstention":
                    continue
                for i, q in enumerate(lst):
                    qs[f"{s}:{r['conversation_id']}:{qtype}:{i}"] = q["question"]
            qtext.update(qs)
            out[ck] = {"messages": [m.content for m in st.messages], "questions": qs, "gold": gold[ck]}
    return out


def load_external(rc5_cache: Path, oracle: Path, lme_s: Path) -> dict:
    qs, convs = [], collections.defaultdict(list)
    # rc5 questions (LoCoMo + LongMemEval oracle), from the query file rc5 ran
    for ln in open(rc5_cache / "queries-rc4-all.jsonl", encoding="utf-8"):
        if ln.strip():
            q = json.loads(ln)
            qs.append(("rc5:" + q["dataset"], q["question_id"], q["question"]))
    # rc5 LoCoMo corpus: every turn (the speaker prefix of the rendering removed)
    for ln in open(rc5_cache / "locomo.jsonl", encoding="utf-8"):
        if ln.strip():
            c = json.loads(ln)
            sp = c.get("metadata", {}).get("speaker")
            t = c["text"]
            if sp and t.startswith(sp + ": "):
                t = t[len(sp) + 2:]
            convs["locomo:" + c["conversation_id"]].append((t, True))
    # rc5 LongMemEval oracle corpus: every turn of every evidence session
    for q in json.load(open(oracle, encoding="utf-8")):
        for sid, sess in zip(q["haystack_session_ids"], q["haystack_sessions"]):
            ck = "lme-oracle:" + sid
            if ck in convs:
                continue
            convs[ck] = [(t["content"], True) for t in sess]
    # LongMemEval_S: questions; every haystack session as a conversation, turns of answer sessions = evidence
    for q in json.load(open(lme_s, encoding="utf-8")):
        qs.append(("lme-s", q["question_id"], q["question"]))
        ans = set(q["answer_session_ids"])
        for sid, sess in zip(q["haystack_session_ids"], q["haystack_sessions"]):
            ck = "lme-s:" + sid
            if ck in convs:
                if sid in ans:
                    convs[ck] = [(t, True) for t, _ in convs[ck]]
                continue
            convs[ck] = [(t["content"], sid in ans) for t in sess]
    return {"questions": qs, "conversations": dict(convs)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--parse", required=True)
    ap.add_argument("--rc5-cache", required=True)
    ap.add_argument("--oracle", required=True)
    ap.add_argument("--lme-s", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    parse = json.loads(Path(a.parse).read_text())
    beam = load_beam(Path(a.raw), parse)
    ext = load_external(Path(a.rc5_cache), Path(a.oracle), Path(a.lme_s))
    res = run_audit(beam, ext)
    res["inputs"] = {
        "rc5_queries_sha256": sha256_file(Path(a.rc5_cache) / "queries-rc4-all.jsonl"),
        "rc5_locomo_sha256": sha256_file(Path(a.rc5_cache) / "locomo.jsonl"),
        "lme_oracle_sha256": sha256_file(Path(a.oracle)),
        "lme_s_sha256": sha256_file(Path(a.lme_s)),
        "parse_sha256": sha256_file(Path(a.parse)),
        "external_questions": len(ext["questions"]),
        "external_conversations": len(ext["conversations"]),
        "external_turns": sum(len(v) for v in ext["conversations"].values()),
        "beam_conversations": len(beam),
        "beam_messages": sum(len(d["messages"]) for d in beam.values()),
        "beam_questions": sum(len(d["questions"]) for d in beam.values()),
    }
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: res[k] for k in ("questions_excluded_counts", "conversations_removed", "families_count")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
