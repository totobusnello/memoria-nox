#!/usr/bin/env python3
"""Build supplementary file S5: the itemized erratum to the technical report (S1), anonymized.

Source: the erratum deposited as version 1.0.7 of the report's record (erratum-v1.0.7.md), passed by
path because it lives outside the repository. The header paragraph that names the deposit, the PDF's
checksum and the source commit is replaced; "L###" line references are moved to S1's numbering (S1 is
the v1.0.6 source plus one line, measured on 807 unique lines); commit hashes are withheld; then the
same RULES and residual check as S1-S3 apply. Nothing else is changed.

    python3 -I build_s5_erratum.py <erratum-v1.0.7.md>
"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_supplements import RULES, residual, OUT

S1_OFFSET = 1
src = pathlib.Path(sys.argv[1]).read_text()
body = src[src.index("## 1. Summary"):]
head = """# Supplementary material S5: erratum to the technical report in S1 (anonymized)

> Anonymized copy prepared for double-anonymized review, with the same replacements as S1 to S4. The
> erratum was deposited with the report as a new version of its public record; the report text itself is
> unchanged, so S1 still reads as before. It lists the errors an audit of the report found; the revised
> manuscript already reflects them.

Sources. "L###" is a line number of S1's text source; each item also names the section and quotes the
text, which locate it in the S1 PDF. "rc5-results" is the results file of the second protocol (withheld
for review); the protocol was frozen in the repository before its first scored call, and the file includes
the post-hoc additions of 2026-12-02. "Ledger" is the audit's internal list of numbered divergences (D1-D86), which is
not deposited. Other evidence paths are relative to the repository unless stated otherwise.

"""
body = re.sub(r"\bL(\d{2,4})\b", lambda m: f"L{int(m.group(1)) + S1_OFFSET}", body)
body = re.sub(r"`[0-9a-f]{7,40}`", "`[commit withheld]`", body)
body = re.sub(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{7,12}\b(?=:)", "[commit withheld]", body)  # git show <hash>:path
body = body.replace("nox-workspace/", "<deployment repository>/")
body = re.sub(r"RESULTADOS-Q4-(\d{4}-\d\d-\d\d)\.md", r"<results file of the \1 runs>", body)  # file name in Portuguese  # the private deployment repository's name
text = head + body
for pat, rep in RULES:
    text = pat.sub(rep, text)
hits = residual(text)
for i, tok, ctx in hits:
    print(f"S5:{i}: identifier {tok!r}: {ctx}")
if hits:
    sys.exit(f"{len(hits)} identifier(s) remain; nothing written")
(OUT / "S5-erratum-to-S1.md").write_text(text)
print("wrote", OUT / "S5-erratum-to-S1.md", len(text.split()), "words")
