# Ingestion unit and search settings in three retrieval studies (data note)

Status: **Zenodo draft, DOI reserved, not yet published.** Reviewed on 2026-12-14 by three adversarial voices
(Kimi, DeepSeek, Grok) at the owner's request, with a second Grok pass; their required changes are applied (#829).
Draft record 25206370 holds v1.0 with the reserved doi:10.5281/zenodo.25206370, publication date 2026-12-14 and
software link `90622b6e` (#831); its metadata and the md5 of its four files match the local build (`--readback`,
no divergence). Publishing is the author's; the concept DOI exists only after it. `NOTE.md` is the source of that
version; the deposit copy replaces its status line with the DOI line, as in `note-unconsulted-memory/`.

The note reads three studies that ran between 2026-12-05 and 2026-12-12 and states what each can support:

| study | design | protocol and results |
|---|---|---|
| LongMemEval_S, nox-mem 3.11.3 against Mem0 2.0.10 raw turns | pre-registered (#791), confirmatory with a post-selection caveat | `eval/q4-comparison/lme-s/PROTOCOL.md`, `RESULTS.md` |
| leg ablation on the same 500 questions | exploratory diagnosis (protocol v2.1, Amendment 1 in #806) | `eval/q4-comparison/leg-ablation/PROTOCOL.md`, `STAGE0.md`, `STAGE-D.md` |
| BEAM transfer test, C-k10 against B | pre-registered on a population not used in the LongMemEval_S choices; the bundle was chosen from the diagnosis (#809, run #813, results #814) | `eval/q4-comparison/confirm-beam/PROTOCOL.md`, `RESULTS.md` |

The production-corpus limit comes from `audits/2026-12-13-notes-chunking-diagnostic.md`, and the evidence
availability statement from `docs/HANDOFF.md` (entry of 2026-12-14).

## Files

| file | what it is |
|---|---|
| `NOTE.md` | the note |
| `PROVENANCE.json` | every number the note prints, with the versioned file, a locator string and a commit on `main` |
| `pdf-build/build-note-pdf.sh` | the PDF, with Paper 3's preamble and layout check; runs the provenance gate first |
| `deposit/` | the Zenodo deposit script, a copy of `note-unconsulted-memory/deposit/deposit-note.py` (never publishes; `--plan` is read-only), and the record's description |

## What the note claims, and at what level

| claim | level |
|---|---|
| nox-mem 3.11.3 ranks LongMemEval_S evidence slightly below Mem0 raw turns, by less than the 0.03 threshold | confirmatory, post-selection; without abstention questions the interval crosses the threshold |
| every evidence session nox-mem left outside the first ten was already outside in the fused order; the dense list alone ranks above Mem0 raw turns | exploratory |
| one file per turn raises an exact dense scan on the same questions | exploratory |
| on BEAM, the bundle (one file per message, k = 10, fusion key by id) beats defaults with block files in EC@4k | confirmatory for the bundle; configuration chosen from the diagnosis |
| on BEAM, the unit change with default search is not distinguishable from the bundle; the switches add a little on block files; not a partition | exploratory |
| which component causes any difference | not shown |
| transfer to other data, PT-BR, the production corpus; answers; agent behaviour | not shown |

What the note supports: the one confirmed difference far above its threshold (BEAM) belongs to a bundle, and no
study identifies which part carries it. The exploratory BEAM arms are consistent with most of it being carried by the
ingestion unit; on LongMemEval_S, lowering the RRF constant to 10 moved the score by no less than the unit change did.

Gate: `python3 -I tools/provenance.py --check note-ingestion-unit`. The gate checks decimal numbers and
percentages; the integer counts and the protocol facts also have claims in `PROVENANCE.json`, checked by hand
against their locators. Every claim carries `line`, the line where its locator starts in the artifact at the
cited commit, so `git show <commit>:<artifact> | sed -n '<line>p'` shows the source.
