#!/usr/bin/env python3
"""Build PROVENANCE.json for the IP&M manuscript: every number must be a number of the published report.

The IP&M article is a condensation of the technical report (paper/paper-tecnico-nox-mem.md, the text
deposited as v1.0.6), plus one re-analysis of existing outputs added in the revision (EXTRA below). It
reports no new run. So the claim this gate can make, and the only one, is: every decimal number or
percentage printed in manuscript.md occurs verbatim in the report, or else in a revision artifact, as
each stands on the base branch. For each number the locator is the report line fragment around its first
occurrence, so `tools/provenance.py --check` re-verifies it against the artifact at that commit.

What this does NOT prove: that a number is used in the same sense as in the report (a value can occur
there in another context). That is checked by reading, and by a reviewer; this gate stops a number that
was mistyped, rounded differently or invented during the condensation.

  python3 paper/publication/ipm/build_provenance.py          # write PROVENANCE.json
  python3 paper/publication/ipm/build_provenance.py --check  # exit 1 if it would change, or a number is unsourced
"""
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from provenance import numbers  # noqa: E402  same tokenizer as the gate

SOURCE = "paper/paper-tecnico-nox-mem.md"
# Numbers the revision added (IP&M desk check, 2026-11-29) are not in the report: they come from a
# re-analysis of existing outputs, versioned as its own artifact. A number is looked up in the report
# first and only then here, so a number the report already carries keeps its report claim.
EXTRA = [
    ("paper/publication/ipm/data/revision-reanalysis-2026-11-29.json",
     "re-analysis of existing per-query outputs added in the IP&M revision (no new run)",
     "2026-11-29"),
    ("paper/publication/ipm/rc5-results-2026-12-01.md",
     "protocol v2 runs (2026-11-29 to 2026-12-02): printed read-out of analyze.py, the M1 diagnostics, "
     "the fact-to-source audit and the one-host latency run",
     "2026-12-02"),
    ("paper/publication/ipm/protocol-mem0-default-2026-11-29.md",
     "protocol v2, including its exploratory section 11 (N-prod ablation) and post-hoc section 12",
     "2026-12-02"),
    ("paper/publication/ipm/data/revision-number-sources-2026-12-02.json",
     "revision numbers recomputed from, or checked against, their primary source by "
     "paper/measurement/revision-number-sources.py",
     "2026-12-02"),
]
# PROVENANCE_BASE exists only to dry-run the gate before the artifacts reach main; CI uses the default.
BASE = os.environ.get("PROVENANCE_BASE", "origin/main")
TEXT = "manuscript.md"


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, text=True).stdout


def main():
    commit = git("log", "-1", "--format=%H", BASE, "--", SOURCE).strip()
    if not commit:
        sys.exit(f"no commit on {BASE} touches {SOURCE}")
    src = git("show", f"{commit}:{SOURCE}")
    src_nums_text = src.replace("−", "-")
    text = (HERE / TEXT).read_text()
    # arXiv identifiers in citations are identifiers, not measurements: ignored, each one named
    ignore = set(re.findall(r"arXiv:(\d{4}\.\d{4,5})", text))
    # DOIs in the reference list are identifiers too: every number-like token inside one is ignored
    for doi in re.findall(r"\b10\.\d{4,9}/[^\s)\]>]+", text):
        ignore |= numbers(doi)
    # three-level section numbers of this manuscript's own headings (4.5.1) are labels, not values
    ignore |= set(re.findall(r"^#{2,4} (\d+\.\d+\.\d+)\b", text, re.M))
    ignore = sorted(ignore)
    extra = []
    for path, population, date in EXTRA:
        c = git("log", "-1", "--format=%H", BASE, "--", path).strip()
        if not c:
            sys.exit(f"no commit on {BASE} carries {path}: merge the artifact before citing it")
        extra.append((path, population, date, c, git("show", f"{c}:{path}")))
    claims, missing = [], []
    for n in sorted(numbers(text) - set(ignore)):
        i = src.find(n)
        if i < 0:
            # the report writes minus as U+2212 in places; the tokenizer strips the sign either way
            i = src_nums_text.find(n)
        if i < 0:
            hit = next((e for e in extra if n in e[4]), None)
            if hit is None:
                missing.append(n)
                continue
            path, population, date, c, body = hit
            j = body.find(n)
            line_lo = body.rfind("\n", 0, j) + 1
            line_hi = body.find("\n", j)
            claims.append({
                "id": "n-" + n.replace("%", "pct").replace(",", "_"),
                "value": n,
                "population": population,
                "date": date,
                "artifact": path,
                "locator": body[line_lo:line_hi if line_hi >= 0 else len(body)].strip(),
                "commit": c[:12],
                "superseded_by": None,
            })
            continue
        a, b = max(0, i - 24), min(len(src), i + len(n) + 24)
        frag = src[a:b]
        # a locator must be a plain substring of the artifact: cut at line breaks around the number
        lo = frag.rfind("\n", 0, i - a) + 1
        hi = frag.find("\n", i - a)
        frag = frag[lo:hi if hi >= 0 else len(frag)]
        claims.append({
            "id": "n-" + n.replace("%", "pct").replace(",", "_"),
            "value": n,
            "population": "carried verbatim from the technical report v1.0.6 (condensation; no new measurement)",
            "date": "2026-11-27",
            "artifact": SOURCE,
            "locator": frag,
            "commit": commit[:12],
            "superseded_by": None,
        })
    if missing:
        print("numbers in the manuscript that the report does not contain:", ", ".join(missing))
    out = {"text": [TEXT], "ignore": ignore, "claims": claims}
    path = HERE / "PROVENANCE.json"
    new = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        old = path.read_text() if path.exists() else ""
        if old != new or missing:
            sys.exit("PROVENANCE.json is stale or a number is unsourced; run build_provenance.py")
        print(f"ok: {len(claims)} numbers sourced ({SOURCE}@{commit[:12]} and the revision artifacts)")
        return
    path.write_text(new)
    print(f"wrote {len(claims)} claims; {len(missing)} unsourced")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
