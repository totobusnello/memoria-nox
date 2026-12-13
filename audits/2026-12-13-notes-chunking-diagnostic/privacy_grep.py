"""Privacy gate for the PR diff: count hits of every ruler anchor, every query text and every gold file name.
Usage: git diff origin/main...HEAD | python3 -I privacy_grep.py <ruler.jsonl>
Prints counts only, never the strings."""
import json, os, re, sys, unicodedata


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


diff = sys.stdin.read()
added = "\n".join(l[1:] for l in diff.split("\n") if l.startswith("+") and not l.startswith("+++"))
nd = norm(added)
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
anchors = [g["anchor"] for r in rows for g in r.get("gold", [])]
queries = [r["query"] for r in rows]
files = sorted({g["source_file"] for r in rows for g in r.get("gold", [])})
basenames = sorted({os.path.splitext(os.path.basename(f))[0] for f in files})


def hits(needles, minlen, window=None):
    n = 0
    for s in needles:
        ns = norm(s)
        probes = [ns] if window is None else [ns[i:i + window] for i in range(0, max(1, len(ns) - window + 1), window)]
        probes = [p for p in probes if len(p) >= minlen]
        if any(p in nd for p in probes):
            n += 1
    return n


print(f"added lines: {len(added.splitlines())}")
print(f"anchors: {len(anchors)}  full-string hits: {hits(anchors, 1)}  any-40-char-window hits: {hits(anchors, 40, 40)}")
print(f"queries: {len(queries)}  full-string hits: {hits(queries, 1)}")
print(f"gold file paths: {len(files)}  hits: {hits(files, 1)}")
# basenames that are dates (daily notes) are not identifying; count the rest
nondate = [b for b in basenames if not re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", b)]
print(f"gold file basenames (non-date): {len(nondate)}  hits: {hits(nondate, 6)}")
