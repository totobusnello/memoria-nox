"""Synthetic fixtures for every case of PROTOCOL.md §4 and §5 (scorer, analyser, gate, journal, meter).
run: python3 -m pytest -q test_score.py"""
import json
import math

import pytest

import analyse
import gate_gold
import journal
import meter
import run_full
import score


def disc(*ranks):
    return sum(1 / math.log2(r + 1) for r in ranks)


# §4 -----------------------------------------------------------------------------------------------------------------

def test_a_result_with_several_turns_expands_in_ascending_order_at_its_rank():
    assert score.ranked([{"turns": [9, 3]}, {"turns": [1]}], {}) == [3, 9, 1]


def test_repeated_turns_count_at_their_first_position_only():
    order = score.ranked([{"turns": [4]}, {"turns": [4, 2]}, {"turns": [2]}, {"turns": [7]}], {})
    assert order == [4, 2, 7]
    assert score.ndcg(order, [2, 4]) == pytest.approx(1.0)
    assert score.ndcg([7, 2], [2]) == pytest.approx(disc(2))


def test_the_list_is_cut_at_ten_after_expansion_and_not_refilled():
    results = [{"turns": list(range(100, 109))}, {"turns": [200, 201]}, {"turns": [5]}]
    assert score.ranked(results, {}) == list(range(100, 109)) + [200]
    # repeats leave holes: 10 results asked, fewer than 10 turns, nothing fetched to fill
    assert score.ranked([{"turns": [1]}] * 10 + [{"turns": [2]}], {}) == [1]


def test_ideal_dcg_is_over_min_of_gold_and_ten():
    gold = list(range(15))
    assert score.ndcg(list(range(10)), gold) == pytest.approx(1.0)
    assert score.recall(list(range(10)), gold) == pytest.approx(10 / 15)
    assert score.ndcg([0], [0, 1]) == pytest.approx(disc(1) / disc(1, 2))
    assert score.ndcg([0], [0, 0]) == pytest.approx(1.0)  # a repeated gold index is one turn
    assert score.ndcg([], [1]) == 0


def test_a_memory_counts_for_every_turn_that_created_or_updated_it():
    ingest = {"per_turn": [{"turn": 0, "events": [{"id": "a", "event": "ADD"}]},
                           {"turn": 6, "events": [{"id": "a", "event": "UPDATE"}, {"id": "b", "event": "ADD"}]},
                           {"turn": 7, "events": [{"id": "a", "event": "NONE"}]}]}
    memories = score.provenance(ingest)
    assert memories == {"a": [0, 6], "b": [6]}
    assert score.ranked([{"id": "b", "turns": [6]}, {"id": "a", "turns": [0]}], memories) == [6, 0]


META = {"id": 3, "tid": 1, "category": "simple", "gold": [1], "turns": 3}


def search_of(results, error=None):
    return {"queries": [{"attempts": 1, "error": error, "results": results}]}


@pytest.mark.parametrize("flag", score.TECHNICAL)
def test_every_failure_scores_zero_even_with_the_gold_ranked_first(flag):
    row = score.question_row(META, "N", [flag], {"per_turn": []}, search_of([{"turns": [1], "score": 1}]))
    assert (row["ndcg10"], row["recall10"], row["flags"]) == (0, 0, [flag])
    assert score.question_row(META, "N", [], None, search_of([{"turns": [1]}]))["ndcg10"] == 1


def ingest_of(arm_turns=3, records=3, with_record=3, unvectored=0, failed=()):
    return {"turns": arm_turns, "per_turn": [{"turn": i, "failed": i in failed} for i in range(arm_turns)],
            "store": {"records": records, "turns_with_record": with_record, "chunks_without_vector": unvectored}}


def test_unit_flags():
    ok = search_of([{"turns": [0]}])
    flags = run_full.unit_flags
    assert flags("N", ingest_of(), ok) == []
    assert flags("N", ingest_of(with_record=2), ok) == ["ingestion_incomplete"]
    assert flags("N", ingest_of(unvectored=1), ok) == ["ingestion_incomplete"]
    assert flags("M0", ingest_of(with_record=2), ok) == ["ingestion_incomplete"]
    assert flags("MN", ingest_of(with_record=2), ok) == []  # a turn with no fact to store is not a failure
    assert flags("MN", ingest_of(failed={1}), ok) == ["ingestion_incomplete"]
    assert flags("M0", ingest_of(records=0, with_record=0), None) == ["empty_store", "ingestion_incomplete"]
    assert flags("MN", ingest_of(records=0, with_record=0), None) == ["empty_store"]
    assert flags("N", None, None) == ["adapter_failed", "ingestion_incomplete"]
    assert flags("N", ingest_of(), None) == ["adapter_failed", "search_error"]
    assert flags("N", ingest_of(), search_of([], "Timeout")) == ["search_error"]
    assert flags("N", ingest_of(), search_of([])) == ["no_results"]


def test_gate_removes_empty_gold_and_fails_on_an_index_that_does_not_exist():
    history = lambda tid, gold: ("c", "g", {"tid": tid, "message_list": [{}] * 3, "QA": {"target_step_id": gold}})
    histories = [history(0, [2]), history(1, [])]
    manifest = {"retained": [{"id": 0, "tid": 0, "turns": 3, "gold": [2]}, {"id": 1, "tid": 1, "turns": 3, "gold": []}]}
    result = gate_gold.check(manifest, histories)
    assert result["passed"] and result["empty_gold"] == [1]
    for gold in ([3], [-1], [1.0], [True]):
        bad = {"retained": [{"id": 0, "tid": 0, "turns": 3, "gold": gold}]}
        result = gate_gold.check(bad, [history(0, gold)])
        assert not result["passed"] and result["gold_out_of_range"] == [0]
    assert not gate_gold.check(manifest, [history(0, [1]), history(1, [])])["passed"]  # manifest differs from data


# §5 -----------------------------------------------------------------------------------------------------------------

def fixture(diff_of, n=200, clusters=20, sample=50, flags=()):
    """M0 = N + diff_of(i); MN = N - 0.1 on the sample."""
    manifest = {"retained": [{"id": i, "tid": i % clusters, "category": "simple" if i % 2 else "noisy", "gold": [0]}
                             for i in range(n)] + [{"id": n, "tid": 0, "category": "noisy", "gold": []}],
                "sample_ids": list(range(sample)) + [n]}
    row = lambda i, arm, value: {"id": i, "tid": i % clusters, "arm": arm, "ndcg10": 0.0 if (i, arm) in flags else value,
                                 "recall10": value, "flags": ["search_error"] if (i, arm) in flags else []}
    rows = [row(i, "N", 0.5) for i in range(n)] + [row(i, "M0", 0.5 + diff_of(i)) for i in range(n)]
    rows += [row(i, "B", 0.3) for i in range(n)]
    return rows + [row(i, "MN", 0.4) for i in range(sample)], manifest


def test_equivalence_when_the_90_interval_is_inside_the_margin():
    p = analyse.analyse(*fixture(lambda i: 0.01 if i % 2 else -0.01))["confirmatory"]
    assert p["equivalent"] and p["reading"] == "equivalent" and p["margin"] == 0.05
    assert p["ci95"][0] <= p["ci90"][0] <= p["difference"] <= p["ci90"][1] <= p["ci95"][1]
    assert (p["questions"], p["clusters"], p["comparison"]) == (200, 20, "M0 - N")


def test_not_shown_gives_a_direction_only_when_the_95_interval_excludes_zero():
    higher = analyse.analyse(*fixture(lambda i: 0.2))["confirmatory"]
    assert not higher["equivalent"] and higher["reading"] == "equivalence not shown; M0 higher (95% interval excludes zero)"
    lower = analyse.analyse(*fixture(lambda i: -0.2))["confirmatory"]
    assert lower["reading"] == "equivalence not shown; N higher (95% interval excludes zero)"
    wide = analyse.analyse(*fixture(lambda i: 0.4 if (i % 20) % 2 else -0.4))["confirmatory"]
    assert wide["reading"] == "equivalence not shown"


def test_the_90_interval_decides_not_the_95():
    base = {"comparison": "M0 - N", "ci90": [-0.04, 0.04], "ci95": [-0.06, 0.06]}
    assert analyse.reading(base)["equivalent"]
    assert not analyse.reading({**base, "ci90": [-0.05, 0.04]})["equivalent"]


def test_bootstrap_resamples_clusters_with_seed_1():
    diffs = [(t, t / 100) for t in range(10) for _ in range(t + 1)]
    boot = analyse.bootstrap(diffs)
    assert len(boot) == 10_000 and boot == analyse.bootstrap(list(reversed(diffs))) != analyse.bootstrap(diffs, seed=2)
    # one cluster: every resample is that cluster, whatever the spread inside it
    assert set(analyse.bootstrap([(0, -1.0), (0, 1.0)], resamples=50)) == {0.0}


def test_mn_is_exploratory_on_the_sample_without_the_90_interval():
    a = analyse.analyse(*fixture(lambda i: 0.0))
    mn = a["exploratory"]["MN_minus_N"]
    assert mn["questions"] == 50 and mn["difference"] == pytest.approx(-0.1) and "ci90" not in mn
    assert mn["label"].startswith("exploratory") and a["removed_questions_without_gold"] == 1
    assert sum(v["questions"] for v in a["exploratory"]["ndcg10_by_category"].values()) == 200
    assert "Reading: **equivalent**" in analyse.markdown(a)


def test_bm25_differences_are_descriptive_with_a_95_interval_and_no_reading():
    a = analyse.analyse(*fixture(lambda i: 0.1, flags={(0, "B")}))
    d = a["descriptive_against_bm25"]
    assert d["label"].startswith("descriptive")
    for name, diff in (("N_minus_B", 0.2), ("M0_minus_B", 0.3)):
        t = d[name]
        assert t["questions"] == 200 and t["difference"] == pytest.approx(diff + 0.3 / 200)
        assert t["ci95"][0] <= t["difference"] <= t["ci95"][1]
        assert not {"ci90", "equivalent", "reading", "margin"} & set(t)
        assert a["sensitivity_without_technical_failures"][name]["questions"] == 199
    assert a["descriptive"]["B"]["questions_scored_zero_by_failure"] == 1
    assert "Against plain BM25" in analyse.markdown(a)


def test_sensitivity_drops_failed_pairs_and_leaves_the_primary_untouched():
    failed = {(i, "M0") for i in range(40)}
    a = analyse.analyse(*fixture(lambda i: 0.0, flags=failed))
    assert a["confirmatory"]["difference"] == pytest.approx(-0.1) and not a["confirmatory"]["equivalent"]
    s = a["sensitivity_without_technical_failures"]
    assert s["M0_minus_N"]["questions"] == 160 and s["M0_minus_N"]["difference"] == 0
    assert a["descriptive"]["M0"]["questions_scored_zero_by_failure"] == 40


def test_an_incomplete_or_duplicated_run_is_refused():
    rows, manifest = fixture(lambda i: 0.0)
    with pytest.raises(SystemExit):
        analyse.analyse(rows[1:], manifest)
    with pytest.raises(SystemExit):
        analyse.analyse(rows + rows[:1], manifest)


# §7: journal and meter ----------------------------------------------------------------------------------------------

def test_a_torn_journal_line_is_dropped_and_appending_continues(tmp_path):
    path = tmp_path / "j.jsonl"
    journal.append(path, {"turn": 0})
    with open(path, "a") as f:
        f.write('{"turn": 1, "ev')
    assert journal.read(path) == [{"turn": 0}]
    journal.append(path, {"turn": 1})
    assert journal.read(path) == [{"turn": 0}, {"turn": 1}]


def test_an_unanswered_request_is_charged_and_an_answered_one_priced(tmp_path):
    path = tmp_path / "calls.jsonl"
    journal.append(path, {"cid": "1", "phase": "start", "kind": "llm"})
    journal.append(path, {"cid": "1", "phase": "end", "kind": "llm", "status": 200, "in": 1000, "out": 0})
    journal.append(path, {"cid": "2", "phase": "start", "kind": "llm", "bytes": 1000})
    calls = journal.calls(path)
    bound = 0.00075 + journal.MAX_OUTPUT_TOKENS * 4.50e-6
    assert [journal.cost(c, 4) for c in calls] == [pytest.approx(0.00075), pytest.approx(bound)]


def test_the_meter_logs_before_sending_and_after_without_text(tmp_path):
    class Url:
        host, path = "api.openai.com", "/v1/chat/completions"

    class Request:
        url, content = Url(), b'{"model": "gpt-5.4-mini", "messages": ["ZZTEXT"]}'

    class Response:
        status_code = 200
        content = json.dumps({"usage": {"prompt_tokens": 5, "completion_tokens": 1}}).encode()

        def read(self):
            pass

    path = tmp_path / "calls.jsonl"
    seen = []
    m = meter.Meter(path)
    m._wrap(lambda client, request: seen.append(len(journal.read(path))) or Response())(None, Request())
    assert seen == [1] and len(journal.read(path)) == 2 and "ZZTEXT" not in path.read_text()
    assert journal.calls(path)[0]["in"] == 5
