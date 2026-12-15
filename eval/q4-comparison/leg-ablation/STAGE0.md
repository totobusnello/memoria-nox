# Stage 0 of the leg-ablation protocol: what ran and what it gave

Protocol: `PROTOCOL.md` (v2.1, approved and frozen 2026-12-08). Code: `analyze.py` (step 1 and the analysis
driver), `stage0.py` (steps 2-4), tests `test_analyze.py`, `test_stage0.py`. Results (small JSON, no chunk text,
no corpus content): `stage0-results/`. Everything below is **exploratory and post-selection** (the 500 questions
were used to choose and to measure 3.11.3); intervals are paired bootstrap, seed 42, 10,000 resamples, 95%,
unadjusted, as LME_S §5. No provider call, no network beyond the host that holds the preserved data.

## Gates

| Gate | Result |
|---|---|
| Restore | PASS. `w-full-rest`, `w-full-attempts`, `w-full-stores` restored; 58,371 files, every one checked by sha256 against `FILES-SHA256.tsv` (0 failures, no extra and no missing file). `stage0-results/restore-gate.txt`. |
| Stage 0 step 1, target (a) | PASS. 3,000 `(store_key, arm)` pairs (500 questions x 6 arms): state and ordered units rebuilt from `state` -> scored attempt `result.json` equal `arms/<arm>.jsonl` field by field, and `score_arm` gives identical per-question metrics. |
| Stage 0 step 1, target (b) | PASS. `scorer.report` on the rebuilt records equals the restored `report.json` in every value (exact float equality on the parsed JSON). The copy of `report.json` in PR #801 is byte-identical to the restored one. |
| B-sess reproduction | PASS, 500/500 lists identical (state, ordered unit ids, session keys, scores, `matched`). B-chunk was therefore run. |

## Step 2: gold displacement (`step2-gold-displacement.json`)

Per question and arm (N-3.11.3, M0, M0-off, N-core, B-sess): for every gold session, its session-view rank, the
rank of its first unit, and the units and sessions above it, split into gold and distractor. Final rankings of
the preserved historical outputs; the step that moved a session is **unavailable** for these arms (no trace).
Summary over 948 gold sessions (all present in every list):

| Arm | gold sessions outside the top 10 sessions | median session rank |
|---|---|---|
| N-3.11.3 | 51 | 2 |
| M0 | 53 | 2 |
| M0-off | 10 | 2 |
| N-core | 30 | 2 |
| B-sess | 65 | 2 |

## Step 3: first-occurrence controls (`step3-first-occurrence.json`), session view only

Population: the turns persisted in the M0 store map (M0 and M0-off read one ingest): 246,595 turns, 491 per
question at the median; every persisted turn is returned by both arms in all 500 questions. Draw: one turn per
session, `numpy.random.default_rng(42)`, same turn for both arms. Sensitivity: per-question mean over seeds
42-141. Median: lower middle for even counts, ties by session key. Mean session-view nDCG@10 (n = 500):

| Arm | draw, seed 42 | draw, mean of 100 seeds | median rule | uncontrolled |
|---|---|---|---|---|
| M0 | 0.6660 | 0.6788 | 0.8028 | 0.9269 |
| M0-off | 0.7819 | 0.7892 | 0.8799 | 0.9612 |
| N-3.11.3 | | | | 0.9119 |

Contrasts, difference [95% interval] (paired SD):

| Contrast | draw, seed 42 | draw, mean of 100 seeds | median rule |
|---|---|---|---|
| N-3.11.3 - M0 (uncontrolled, reference) | -0.0150 [-0.0288; -0.0013] (0.157) | | |
| M0 - M0-off (uncontrolled, reference) | -0.0344 [-0.0490; -0.0205] (0.158) | | |
| M0 control - M0 | -0.2608 [-0.2895; -0.2333] (0.318) | -0.2481 [-0.2651; -0.2316] (0.191) | -0.1241 [-0.1452; -0.1036] (0.238) |
| M0-off control - M0-off | -0.1793 [-0.2025; -0.1561] (0.267) | -0.1721 [-0.1872; -0.1570] (0.172) | -0.0813 [-0.0979; -0.0653] (0.186) |
| N-3.11.3 - M0 control | +0.2458 [+0.2174; +0.2752] (0.333) | +0.2331 [+0.2151; +0.2517] (0.207) | +0.1090 [+0.0877; +0.1312] (0.248) |
| N-3.11.3 - M0-off control | +0.1300 [+0.1041; +0.1553] (0.292) | +0.1227 [+0.1042; +0.1409] (0.208) | +0.0319 [+0.0128; +0.0512] (0.221) |
| M0 control - M0-off control | -0.1159 [-0.1365; -0.0958] (0.229) | -0.1104 [-0.1207; -0.1003] (0.116) | -0.0771 [-0.0932; -0.0615] (0.180) |

Both controls are descriptive; neither bounds causally how much of the lead is the number of units (§2.3). Hit@10
and Recall@10 for every row are in the JSON.

## Step 4: lexical unit control (`step4-bchunk.json`), session view only

In-memory FTS5 over the persisted `chunk_text` of each N-3.11.3 store, `unicode61 remove_diacritics 2`, the same
distinct query tokens joined by OR, ranked by `(bm25, session_key, chunk_id)`, first occurrence per session,
unmatched sessions appended once in key order.

| Arm | nDCG@10 (session) | Hit@10 | Recall@10 |
|---|---|---|---|
| B-chunk | 0.8776 | 0.982 | 0.9410 |
| B-sess | 0.8997 | 0.990 | 0.9519 |
| N-3.11.3 (reference) | 0.9119 | 0.992 | 0.9605 |

| Contrast | Difference [95% interval] (paired SD) |
|---|---|
| B-chunk - B-sess | -0.0220 [-0.0311; -0.0134] (0.100) |
| N-3.11.3 - B-chunk | +0.0342 [+0.0185; +0.0506] (0.182) |
| N-3.11.3 - B-sess (reference; equals the LME_S figure) | +0.0122 [-0.0019; +0.0268] (0.165) |

As the protocol states, the B-chunk - B-sess difference measures the change of indexed document (length,
document frequency, nox-mem's text preparation), not segmentation alone.

## Assumptions made where the protocol is silent

- M0 and M0-off share one store (`run_study.SYSTEM` maps both to `m0`), so one population, one drawn turn per
  session and one map serve both; the "same turn for both" condition holds by construction.
- "Each session": the sessions of the question's scorer-table entry; a session with no persisted turn gets no
  draw and is appended as absent. In this run every session of every question has at least one persisted turn
  (checked on the restored maps: 0 sessions without turns, 0 map sessions outside the question).
- Draw mechanics: sessions in ascending key, one `rng.integers(0, n)` call each, over that session's turn
  indices in ascending order, from a fresh generator per call and per question (so the same turn indices are
  drawn for every question with the same shape).
- Sensitivity row: per-question mean of the three metrics over seeds 42-141, then the same contrast code.
- Median rule: the unit placed for a session is the unit at its median rank; "rank" is the arm's own `rank`.
- B-chunk: the store's chunks are all `chunks` rows ordered by id; the session of a chunk comes from
  `source_file` (`corpus/<key>.md`); bm25 over a fresh in-memory index, built per question.
- The B-sess re-run is the unmodified `bsess_arm.cmd_ingest`/`cmd_search`, in-process, on a temporary directory
  per question, over the blind `arm-input.jsonl`.
- New arm names (`B-chunk`, the control names, and the stage D names of §4) are validated in `analyze.py`; the
  scorer's own `ARMS` tuple is left as is and its `validate_arm` is called unchanged.
- The committed copy of `report.json` named in the task is not on `main` yet (PR #801); it was compared from
  that PR's branch and is byte-identical to the restored one.

## Not covered

Stage D (needs nox-mem 3.11.5), the per-question lists of B-chunk (kept outside git), the stability analysis, and
any interpretation beyond what the protocol allows.
