#!/usr/bin/env python3
"""Ruler v4 feasibility: aggregate counts on a FROZEN copy of the production database.

Read-only by construction: the database is opened with `mode=ro&immutable=1`, so SQLite takes no lock and writes no
-wal/-shm. The caller checks the file's sha256 before and after (run_feasibility.sh).

Privacy: the corpus is the owner's private notes and this repository is public. The output holds counts, quantiles
and rates per STRATUM only. No chunk text, span, file name, path, extension or chunk id is printed or written; the
spans sampled for the uniqueness probe live in memory only and are discarded. `assert_aggregate_only()` refuses to
emit any string value that is not a stratum or key name fixed in this file.

What it measures, per stratum (strata are fixed in PROTOCOL.md §3.1 and below, built on the 2026-12-13 kinds):
  - chunks, distinct source files, chunks per file (median, p90, max), files with one chunk;
  - chunk length in characters (median, p10, p90) and the share of chunks under 200 characters;
  - exact-duplicate rows inside the stratum and rows whose text also occurs in ANOTHER stratum (normalised text);
  - share of chunks with a vector (vec_chunk_map) and with a source_date;
  - span uniqueness: for SPAN_SAMPLES chunks drawn per stratum (seeded), one span of 80, 120 and 160 normalised
    characters at a uniform offset, trimmed to word boundaries, searched in the whole normalised corpus. Reported:
    share found exactly once, share found more than once inside one source file only, share found in more than one
    file, and share whose other occurrences include another stratum.

Usage (on the research host): feasibility_counts.py <db> [--seed N] [--samples N] > out.json
"""
import argparse, bisect, collections, hashlib, json, random, re, sqlite3, statistics, sys, unicodedata

# ---- strata: the 2026-12-13 kinds (audits/2026-12-13-notes-chunking-diagnostic/kinds.py), grouped ----
MEMDIR = re.compile(r"^(?:memory|agents/[^/]+/memory)$")
DATED = re.compile(r"^\d{4}-\d{2}-\d{2}")
REPORT = re.compile(r"^memory/(?:reports|digests|dreaming|archive|_archive|\.dreams)(?:/|$)")


def kind_of(source_file, section, chunk_type):
    """Byte-for-byte the rule of audits/2026-12-13-notes-chunking-diagnostic/kinds.py (first match wins)."""
    parts = (source_file or "").split("/")
    d, base = "/".join(parts[:-1]), parts[-1]
    if section in ("compiled", "frontmatter", "timeline"):
        return f"entity-{section}"
    if d == "memory/mac-docs" or d.startswith("memory/mac-docs/"):
        return "personal-doc"
    if d == "tools/nox-mem/cache" or d.startswith("tools/nox-mem/cache/"):
        return "ocr-cache"
    if d == "shared/imports" or d.startswith("shared/imports/"):
        return "import"
    if d == "sessions" or d.startswith("sessions/"):
        return "session"
    if d == "events" or d.startswith("events/"):
        return "event-log"
    if MEMDIR.match(d) and DATED.match(base):
        return "daily-note"
    if chunk_type == "lesson" or d in ("shared/lessons", "memory/lessons") or d.startswith("shared/lessons/"):
        return "lesson"
    if chunk_type == "decision" or d in ("shared/decisions", "memory/decisions") or d.startswith("shared/decisions/"):
        return "decision"
    if MEMDIR.match(d) or d == "memory/feedback":
        return "typed-memory"
    if REPORT.match(d + "/"):
        return "report-digest"
    if chunk_type == "graph_node":
        return "graph-node"
    if d == "docs" or d.startswith("docs/"):
        return "doc"
    if d == "shared" or d.startswith("shared/") or (d == "" and chunk_type == "shared"):
        return "shared-other"
    return "other"


NOTES_ENTITIES = {"daily-note", "event-log", "lesson", "decision", "typed-memory", "report-digest",
                  "entity-compiled", "entity-frontmatter", "entity-timeline", "shared-other"}
STRATA = ["personal-doc", "ocr-cache", "notes-entities", "session", "import", "other"]


def stratum_of(kind):
    if kind in ("personal-doc", "ocr-cache", "session", "import"):
        return kind
    if kind in NOTES_ENTITIES:
        return "notes-entities"
    return "other"          # doc, graph-node, other


def norm(s):
    """The resolver's normalisation (eval/resolve-gold-anchors.py): NFKD, drop combining marks, collapse
    whitespace, lowercase."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def q(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    i = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))
    return xs[i]


ALLOWED_STRINGS = set(STRATA) | {"all"}


def assert_aggregate_only(obj, path="$"):
    """Refuse to emit anything that is not a number, a bool, None, or a fixed stratum/key name."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str) or not re.fullmatch(r"[a-z0-9_@\-]+", k):
                raise SystemExit(f"privacy guard: key {path}.{k!r} is not a fixed key name")
            assert_aggregate_only(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_aggregate_only(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        if obj not in ALLOWED_STRINGS and not re.fullmatch(r"[0-9a-f]{64}|[0-9T:\-Z]+", obj):
            raise SystemExit(f"privacy guard: string value at {path} is not a stratum name, a sha256 or a timestamp")
    elif obj is None or isinstance(obj, (int, float, bool)):
        return
    else:
        raise SystemExit(f"privacy guard: unexpected type at {path}")


def trim_to_words(text, start, length):
    """A span of about `length` characters starting near `start`, extended/trimmed to whole tokens."""
    end = min(len(text), start + length)
    # move start forward to the next token boundary (unless at 0), end back to the previous one
    if start > 0 and text[start - 1] != " ":
        nxt = text.find(" ", start)
        start = nxt + 1 if nxt != -1 and nxt + 1 < end else start
    if end < len(text) and text[end] != " ":
        prv = text.rfind(" ", start, end)
        end = prv if prv > start else end
    return text[start:end].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--samples", type=int, default=150, help="span probes per stratum")
    a = ap.parse_args()

    con = sqlite3.connect(f"file:{a.db}?mode=ro&immutable=1", uri=True)
    rows = con.execute("SELECT id, source_file, chunk_text, chunk_type, section, source_date FROM chunks "
                       "ORDER BY id").fetchall()
    vec_ids = {r[0] for r in con.execute("SELECT chunk_id FROM vec_chunk_map")}
    con.close()

    per = {s: {"chunks": 0, "files": collections.Counter(), "len": [], "short": 0, "vec": 0, "dated": 0,
               "hashes": collections.Counter()} for s in STRATA}
    hash_strata = collections.defaultdict(set)
    texts, starts, chunk_stratum, chunk_file = [], [], [], []
    pos = 0
    by_stratum_idx = collections.defaultdict(list)
    kinds = collections.Counter()
    for i, (cid, sf, txt, ctype, section, sdate) in enumerate(rows):
        k = kind_of(sf, section, ctype)
        kinds[k] += 1
        s = stratum_of(k)
        p = per[s]
        p["chunks"] += 1
        p["files"][sf] += 1
        L = len(txt or "")
        p["len"].append(L)
        p["short"] += L < 200
        p["vec"] += cid in vec_ids
        p["dated"] += bool(sdate)
        n = norm(txt)
        h = hashlib.sha1(n.encode()).digest()
        p["hashes"][h] += 1
        hash_strata[h].add(s)
        texts.append(n)
        starts.append(pos)
        chunk_stratum.append(s)
        chunk_file.append(sf)
        by_stratum_idx[s].append(i)
        pos += len(n) + 1
    corpus = "\x00".join(texts)

    out = {"n_chunks": len(rows), "seed": a.seed, "span_samples_per_stratum": a.samples, "strata": {},
           "kinds": dict(kinds)}
    rnd = random.Random(a.seed)
    for s in STRATA:
        p = per[s]
        cpf = list(p["files"].values())
        dup_rows = sum(c - 1 for c in p["hashes"].values() if c > 1)
        cross_rows = sum(c for h, c in p["hashes"].items() if len(hash_strata[h]) > 1)
        st = {
            "chunks": p["chunks"],
            "share_of_chunks": round(p["chunks"] / len(rows), 4),
            "files": len(cpf),
            "chunks_per_file_median": q(cpf, 0.5), "chunks_per_file_p90": q(cpf, 0.9),
            "chunks_per_file_max": max(cpf) if cpf else None,
            "files_with_one_chunk": sum(1 for c in cpf if c == 1),
            "files_with_10_or_more_chunks": sum(1 for c in cpf if c >= 10),
            "len_p10": q(p["len"], 0.1), "len_median": q(p["len"], 0.5), "len_p90": q(p["len"], 0.9),
            "share_under_200_chars": round(p["short"] / max(1, p["chunks"]), 4),
            "exact_duplicate_rows": dup_rows,
            "rows_whose_text_occurs_in_another_stratum": cross_rows,
            "share_with_vector": round(p["vec"] / max(1, p["chunks"]), 4),
            "share_with_source_date": round(p["dated"] / max(1, p["chunks"]), 4),
            "span_uniqueness": {},
        }
        pool = [i for i in by_stratum_idx[s] if len(texts[i]) >= 240]
        st["chunks_eligible_for_span_probe"] = len(pool)
        picks = rnd.sample(pool, min(a.samples, len(pool))) if pool else []
        for L in (80, 120, 160):
            c = collections.Counter()
            other_strata = collections.Counter()
            for i in picks:
                t = texts[i]
                start = rnd.randrange(0, max(1, len(t) - L))
                span = trim_to_words(t, start, L)
                if len(span) < L * 0.6:
                    c["too_short_after_trim"] += 1
                    continue
                hits, k = [], corpus.find(span)
                while k != -1 and len(hits) < 50:
                    hits.append(bisect.bisect_right(starts, k) - 1)
                    k = corpus.find(span, k + 1)
                files = {chunk_file[j] for j in hits}
                if len(hits) == 1:
                    c["unique"] += 1
                elif len(files) == 1:
                    c["repeated_within_one_file"] += 1
                else:
                    c["in_several_files"] += 1
                if any(chunk_stratum[j] != s for j in hits):
                    c["also_in_another_stratum"] += 1
                    for j in hits:
                        if chunk_stratum[j] != s:
                            other_strata[chunk_stratum[j]] += 1
                c["probed"] += 1
            st["span_uniqueness"][f"len_{L}"] = dict(c)
            if L == 120:
                st["span_uniqueness"]["other_stratum_hits_at_120"] = dict(other_strata)
        out["strata"][s] = st
    assert_aggregate_only(out)
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
