# Cover letter, resubmission (to the editor; not sent to reviewers)

Dear Editor,

Please find the revised manuscript IPM-D-26-10125, "nox-mem: a single-file hybrid memory for LLM agents,
and a pre-specified comparison against five memory systems", which addresses the six comments of the
desk assessment. The Response to the Editor, uploaded with the files, quotes each comment and states
what changed and where.

The revision changes the main result. Checking the manuscript's claims against their sources, we found
that the run behind the submitted version's lead over Mem0 had not run Mem0 as described (no fact
extraction, no BM25 leg, a non-default store) and had scored our evaluation harness rather than the
released package. We ran the comparison again under a protocol published in the public repository
before its first scored call. Against Mem0 with LLM extraction, the released package shows no overall
difference in retrieval; extraction raised indexing spend about 60-fold; and Mem0 without extraction
outperforms the released package (exploratory). The manuscript now reports this result, and the earlier
lead is described as a finding about how such comparisons fail.

Three points the editor should know:

1. **Preprint and erratum.** The article condenses a technical report deposited on Zenodo under CC BY
   4.0 (doi:10.5281/zenodo.22649268). Version 1.0.7 of that record, published on 2026-12-02, adds an
   itemized erratum to the report from the same audit; the report itself is unchanged. The journal's
   policy does not count a preprint as prior publication. The report and this manuscript share an author
   and the system's name, so a reviewer who searches for the name can find the report.
2. **New measurements.** Unlike the first submission, the revision reports new runs (the second
   protocol, a fact-to-source audit and a one-host latency measurement). A provenance file, checked in
   continuous integration on the revision branch of the public repository, ties the manuscript's sourced claims to the artifacts
   they come from.
3. **Generative AI.** Its use is declared in the manuscript, in the form the journal asks for, including
   the LLM reviewers that challenged the revised thesis.

The manuscript has not been submitted elsewhere and is not under consideration by another journal. The
author developed the system evaluated and has no financial relationship with the developers of the
compared systems. The anonymized supplementary files S1 to S5 accompany the submission: S2 now carries
an erratum to two statements of its Section S5.1.9, and S5, new, is the itemized erratum to the report in
S1 (the same erratum as version 1.0.7 of the record).

Sincerely,

Luiz Antonio Busnello
Independent Researcher
ORCID 0009-0007-5911-8141
