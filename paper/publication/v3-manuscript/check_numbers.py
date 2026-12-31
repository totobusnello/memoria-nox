#!/usr/bin/env python3
"""Checks manuscript.md against the deposited protocol and pilot. Exit 0 only if:
(a) every number in the manuscript appears in PROTOCOL.md or PILOT.md, or is in EXTRA with the file that holds it;
(b) the claims in PAIRS are worded in the manuscript and in the source with the same value;
(c) no result of the v3 study is in the text: abstract and results carry only the fixed numbers, and every value cell
    of the results tables is a [RESULT ...] marker.
Limit: (a) is membership, so two protocol numbers swapped outside PAIRS are not caught.

usage: check_numbers.py [manuscript.md]"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V3 = ROOT / "eval/memory-compare-v3"
NUM = re.compile(r"\d+(?:[.,]\d+)*")

# number -> file (relative to ROOT) that must contain the given text
EXTRA = {
    "0009": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "0007": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "5911": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "8141": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", "0009-0007-5911-8141"),
    "1.0": ("paper/publication/zenodo-protocol-v3/zenodo-metadata.json", '"version": "1.0"'),
    "01": ("docs/HANDOFF.md", "2026-12-31T01:47:37Z"),
    "31": ("docs/HANDOFF.md", "2026-12-31T01:43:04Z"),
    "43": ("docs/HANDOFF.md", "01:43:04Z"),
    "04": ("docs/HANDOFF.md", "01:43:04Z"),
    "47": ("docs/HANDOFF.md", "01:47:37Z"),
    "37": ("docs/HANDOFF.md", "01:47:37Z"),
}
for n, c in [("92", "aggregative"), ("94", "comparative"), ("92", "conditional"), ("91", "knowledge_update"),
             ("94", "noisy"), ("93", "post_processing"), ("93", "simple")]:
    EXTRA.setdefault(n, ("eval/memory-compare-v3/manifest.json", f'"{c}": {n}'))

# (regex that must match the manuscript, source file in V3, regex that must match the source)
PAIRS = [
    (r"\*\*649 retained histories\*\* and 91,772 turns", "PROTOCOL.md", r"91,772"),
    (r"in 50 user clusters", "PROTOCOL.md", r"There are 50 clusters"),
    (r"900 histories, 700 of them", "PROTOCOL.md", r"900 histories, 700 of them"),
    (r"\(48 histories\)", "PROTOCOL.md", r"\(48 histories\)"),
    (r"216 of the 649", "PROTOCOL.md", r"216 of the 649"),
    (r"nox-mem 3\.11\.6", "PROTOCOL.md", r"nox-mem 3\.11\.6"),
    (r"Mem0 2\.2\.1", "PILOT.md", r"mem0ai 2\.2\.1"),
    (r"200 retained histories \(28,271 turns\)", "PROTOCOL.md", r"200 retained histories.*|\(28,271 turns\)"),
    (r"margin of 0\.05", "PROTOCOL.md", r"margin\s+\*\*0\.05\*\*"),
    (r"at 5% each", "PROTOCOL.md", r"at 5% each"),
    (r"10,000 resamples and seed 1", "PROTOCOL.md", r"10,000\s+resamples,\s+seed\s+1\b"),
    (r"deviation 0\.35, intra-cluster correlation 0\.02", "PROTOCOL.md",
     r"SD 0\.35 and\s+intra-cluster correlation 0\.02"),
    (r"90% for a true difference of zero and 62% for 0\.02 \(78% and 52%", "PROTOCOL.md",
     r"90% if the true difference is zero and 62% if it is 0\.02 \(at a correlation of 0\.05: 78% and 52%\)"),
    (r"k1 1\.5, b 0\.75, epsilon 0\.25", "PROTOCOL.md", r"k1 1\.5, b 0\.75, epsilon 0\.25"),
    (r"cap is US\$ 130.*\(US\$ 1\.63\)", "PROTOCOL.md", r"--cap 130 --prior-usd 1\.63"),
    (r"US\$ 62\.61 and 37\.3 hours", "PROTOCOL.md", r"\*\*62\.61\*\* \| \*\*37\.3 h\*\*"),
    (r"79% of MN input", "PROTOCOL.md", r"79% of MN input"),
    (r"741 turns in all", "PILOT.md", r"741 in all"),
    (r"705 in MN", "PILOT.md", r"705 of the 741"),
    (r"RRF|Reciprocal Rank Fusion \(k=60\), weights 1/1, 20 full-text", "PILOT.md", r"k=60, weights 1/1, 20 FTS"),
    (r"threshold of 0\.1", "PILOT.md", r"threshold 0\.1"),
    (r"recall@10 of 0\.60", "PROTOCOL.md", r"recall@10 0\.60"),
    (r"overlap 0\.33 against 0\.02", "PROTOCOL.md", r"0\.33 against 0\.02"),
]


def clean(text: str) -> str:
    """Drops what is not a claim: ids, hashes, DOIs, URLs, code spans, headings' numbers, citation years."""
    text = re.sub(r"https?://\S+|10\.\d{4,}/[\w./-]*\w|arXiv:\S+|IPM-D-26-10125", " ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"^(#+)\s+\d+(\.\d+)*\.?", r"\1", text, flags=re.M)
    text = re.sub(r"Sections? \d(\.\d)?(, \d(\.\d)?)*", " ", text)
    text = re.sub(r"(et al\.|& \w+|Lakens|Schuirmann),? \(?(19|20)\d\d\b\)?", " ", text)
    return re.sub(r"(nDCG|recall)@10|BM25|Mem0|\bM0\b|\bRO\d|\bB?M25\b|\bk1\b|F1|sha256|\bv[23]\b", " ", text)


def section(text: str, title: str) -> str:
    m = re.search(rf"^## {title}.*?(?=^## |\Z)", text, re.M | re.S)
    if not m:
        sys.exit(f"section not found: {title}")
    return m.group(0)


def main() -> int:
    text = (Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "manuscript.md").read_text()
    errors = []
    sources = (V3 / "PROTOCOL.md").read_text() + (V3 / "PILOT.md").read_text()
    known = set(NUM.findall(sources))
    for n in sorted(set(NUM.findall(clean(text)))):
        if n in known:
            continue
        if n not in EXTRA or EXTRA[n][1] not in (ROOT / EXTRA[n][0]).read_text():
            errors.append(f"number not in protocol or pilot: {n}")
    for mine, src, theirs in PAIRS:
        if not re.search(mine, text):
            errors.append(f"claim missing or changed in manuscript: {mine}")
        if not re.search(theirs, (V3 / src).read_text()):
            errors.append(f"claim missing in {src}: {theirs}")

    # (c) no results
    fixed = {"Abstract": {"3.11.6", "2.2.1", "649", "50", "0.05", "90%", "95%", "200"},
             "5\\. Results": {"0.05", "90%", "95%", "0"}}
    for title, allowed in fixed.items():
        body = re.sub(r"\[RESULT[^\]]*\]", " ", clean(section(text, title)))
        for n, pct in re.findall(r"(\d+(?:[.,]\d+)*)(%?)", body):
            if n + pct not in allowed:
                errors.append(f"unexpected number in {title[-8:]}: {n}{pct}")
    rows = [r for r in section(text, "5\\. Results").splitlines() if r.startswith("|")]
    header = False
    for i, row in enumerate(rows):
        cells = [c.strip() for c in row.strip("|").split("|")]
        if set(row) <= set("|-") or (i + 1 < len(rows) and set(rows[i + 1]) <= set("|-")):
            continue
        header = header or bool(cells)
        for c in cells:
            label = re.fullmatch(r"(N|M0|B|MN|MN \(exploratory\)|[MN0]+ − [MNB0]+|[a-z_]+|0\.05)", c)
            if not label and not re.fullmatch(r"\[RESULT[^\]]*\]", c):
                errors.append(f"result cell filled: {c!r}")
    if not header:
        errors.append("no results table found")
    if re.search(r"(nDCG|recall)@10 (was|of|=) 0\.\d+(?! on this file)", section(text, "6\\. Discussion")):
        errors.append("score in discussion")
    for e in errors:
        print("FAIL", e)
    print(f"{len(errors)} failures; {len(set(NUM.findall(clean(text))))} distinct numbers; {len(PAIRS)} paired claims; "
          f"{text.count('[RESULT')} result markers")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
