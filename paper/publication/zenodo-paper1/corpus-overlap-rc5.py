#!/usr/bin/env python3
"""Look for runs of N consecutive words of the corpora or questions inside the public record.

Needs the corpus and query files (restricted record). Usage:
    corpus-overlap-rc5.py <public_folder> <out.txt> <source.jsonl> [<source.jsonl> ...]
Text is lowercased and reduced to letters and digits. Matches are reported by file and count; the matched
words are printed only to stdout, never to <out.txt>.
"""
import io, json, re, sys, tarfile
from pathlib import Path

N = 8
WORD = re.compile(r"[a-z0-9]+")


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def grams(text):
    w = WORD.findall(text.lower())
    for i in range(len(w) - N + 1):
        yield " ".join(w[i:i + N])


def members(name, data):
    if name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for m in t.getmembers():
                if m.isfile():
                    yield from members(f"{name}::{m.name}", t.extractfile(m).read())
        return
    yield name, data.decode("utf-8", errors="replace")


folder, out, sources = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
corpus = set()
for src in sources:
    for line in open(src, encoding="utf-8"):
        if line.strip():
            for s in strings(json.loads(line)):
                corpus.update(grams(s))

SKIP = {"corpus-overlap-2026-12-27.txt", "PUBLIC-SHA256SUMS.txt"}
checked, found = 0, {}
for p in sorted(folder.iterdir()):
    if p.name in SKIP:
        continue
    for loc, text in members(p.name, p.read_bytes()):
        checked += 1
        # JSON escapes would split words, so decode JSON files before comparing
        if loc.endswith(".json"):
            try:
                text = "\n".join(strings(json.loads(text)))
            except ValueError:
                pass
        hit = sorted({g for g in grams(text) if g in corpus})
        if hit:
            found[loc] = hit

lines = [f"Overlap of the public record with the corpora and questions, run 2026-12-27 by the author's assistant with corpus-overlap-rc5.py.",
         f"Method: any run of {N} consecutive words (lowercased, letters and digits only) from the source files that also occurs in a public file.",
         f"Source files: {', '.join(Path(s).name for s in sources)} (restricted record). Distinct source runs: {len(corpus)}.",
         f"Public files and archive members checked: {checked}. With at least one shared run: {len(found)}.",
         f"Not detected by this method: excerpts shorter than {N} words and paraphrases.", ""]
lines += [f"  {len(v)} shared run(s): {k}" for k, v in found.items()] or ["  none"]
out.write_text("\n".join(lines) + "\n")
print(lines[3])
for k, v in found.items():
    print(f"  {len(v):4d}  {k}\n        e.g. {v[0]}")
