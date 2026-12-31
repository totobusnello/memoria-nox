# Response to the review of IPM-D-26-10125 (skeleton)

**Status: skeleton.** The decision letter belongs to the journal and is not in the repository. Every item marked
`[LETTER: ...]` needs the original text. The numbering of the letter (8 Major, 16 Minor issues) is known; the content of
each number is not reproduced here, and no point below is assigned to a number by guess. The protocol records that the
study was designed against Major issues 1, 2, 4 and 6.

Whether this letter is sent at all depends on the venue (see `OPEN.md`): a rejection does not invite a revision, so for
the same journal it would accompany a new submission, and elsewhere it may only be an internal checklist.

---

Dear Editor,

This is a new study, not a revision of manuscript IPM-D-26-10125. It asks one question of one released package, on a
dataset the earlier manuscript did not use. We list below what it changes in response to the review and what it leaves
unanswered. Many criticisms of the earlier manuscript concern material that this one drops; dropping it is not an
answer to the criticism.

## Part 1. Major issues, point by point

| # | Issue as written | What the new study does | What it does not answer | Section |
|---|---|---|---|---|
| 1 | [LETTER: Major 1, quoted] | [match after reading; the protocol states the design addresses it] | [fill] | [fill] |
| 2 | [LETTER: Major 2, quoted] | [match after reading; addressed by design per protocol] | [fill] | [fill] |
| 3 | [LETTER: Major 3, quoted] | [fill] | [fill] | [fill] |
| 4 | [LETTER: Major 4, quoted] | [match after reading; addressed by design per protocol] | [fill] | [fill] |
| 5 | [LETTER: Major 5, quoted] | [fill] | [fill] | [fill] |
| 6 | [LETTER: Major 6, quoted] | [match after reading; addressed by design per protocol] | [fill] | [fill] |
| 7 | [LETTER: Major 7, quoted] | [fill] | [fill] | [fill] |
| 8 | [LETTER: Major 8, quoted] | [fill] | [fill] | [fill] |

## Part 2. Problems recorded from the review, and the state of each

These are the problems our own record lists as lessons of the rejection (`docs/LICOES-IPM-2026-12-27.md`). They are our
summary, not the reviewers' words. They feed Part 1 once the letter is at hand.

| Problem | State | What the new study does | What remains open |
|---|---|---|---|
| "Pre-specified" could not be verified | Addressed | Protocol, code and manifest deposited with a DOI before any retained history was processed; analyses labelled PRE or POST (Sections 3, 4) | The dataset was chosen after BM25 runs on development items |
| Scored system differed from the described system | Addressed | The package from npm, with integrity and lockfile recorded and configuration read back (3.2) | Results hold for version 3.11.6 only |
| Third-party baseline outside its documented default | Partly | M0 has a smoke test of every leg it can have; MN keeps Mem0's extraction and embedder defaults (3.2) | `infer=False` is not Mem0's default; MN changes model, store and one option; no maintainer of Mem0 reviewed the setup |
| Pooling hid opposite effects; no difference read as equivalence | Addressed | One dataset file, one test, margin fixed before the run, TOST, rule that "not shown" is not "equivalent" (4) | One dataset gives no evidence about others; power was estimated from other data |
| Diagnosis and evaluation on the same queries | Addressed within limits | Test set excludes opened items by a script (3.1) | 216 retained histories share a user id with an opened item; paraphrases unchecked |
| Evidence lost or not delivered | Addressed by plan | Protocol and code deposited; per-question outputs to be deposited after the run | Results deposit does not exist yet; stores are not deposited |
| Small audit with LLM readers | Not applicable | No label-based measure; the outcome is retrieval of turns marked by the benchmark | Nothing about whether an extracted memory is faithful to its source |
| Ablation that favoured by construction | Removed | No ablation | No statement about which component produces any effect |
| Cost and latency not comparable | Partly | Every call metered, one host, rotating order, network time apart (3.5) | Descriptive only; list price; local Mem0, not a hosted deployment |
| Comparison with published numbers not re-run | Addressed | All arms run on the same questions | No judge-based accuracy at all |
| Abstract and title larger than the body | Addressed in draft | Abstract limited to the fixed analyses and states the limits | Needs the claim table check after results (G2) |
| Contradictions between text and sources | Partly | References checked in Crossref or arXiv; numbers of the method checked by script against protocol and pilot | No independent reading yet |
| Silent failures of long runs | Addressed | Failures counted from the store, three attempts, stop rule (3.4) | MN run once; three realisations do not fit the budget |
| Conflict of interest and independence | Partly | Declared, with the origin of the ingestion unit | No independent re-run |
| Audit after submission | Open | Protocol was reviewed before the run | The manuscript needs an adversarial audit against primary sources before any submission |

## Part 3. What the new study does not try to answer

- Whether either system produces better answers.
- Comparisons with Zep, EverOS, Letta or MemOS.
- The effect of LLM extraction on retrieval.
- The contribution of nox-mem's ranking components, salience formula or shadow gate.
- Long histories, other languages, production corpora.
- The theoretical and practical implications of the earlier manuscript, which would need new evidence.

## Part 4. Minor issues

| # | Issue as written | Applies to the new manuscript? | Change |
|---|---|---|---|
| 1 | [LETTER: Minor 1] | [fill] | [fill] |
| 2 | [LETTER: Minor 2] | [fill] | [fill] |
| 3 | [LETTER: Minor 3] | [fill] | [fill] |
| 4 | [LETTER: Minor 4] | [fill] | [fill] |
| 5 | [LETTER: Minor 5] | [fill] | [fill] |
| 6 | [LETTER: Minor 6] | [fill] | [fill] |
| 7 | [LETTER: Minor 7] | [fill] | [fill] |
| 8 | [LETTER: Minor 8] | [fill] | [fill] |
| 9 | [LETTER: Minor 9] | [fill] | [fill] |
| 10 | [LETTER: Minor 10] | [fill] | [fill] |
| 11 | [LETTER: Minor 11] | [fill] | [fill] |
| 12 | [LETTER: Minor 12] | [fill] | [fill] |
| 13 | [LETTER: Minor 13] | [fill] | [fill] |
| 14 | [LETTER: Minor 14] | [fill] | [fill] |
| 15 | [LETTER: Minor 15] | [fill] | [fill] |
| 16 | [LETTER: Minor 16] | [fill] | [fill] |

Sincerely,
The author
