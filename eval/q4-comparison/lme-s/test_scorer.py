"""Tests of the LongMemEval_S scorer (PROTOCOL.md §5)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scorer as S  # noqa: E402


def T(qid, gold, sessions, qtype="multi-session"):
    return {"store_key": f"st_{qid}", "question_id": qid, "question_type": qtype,
            "base_id": qid.removesuffix("_abs"), "gold_keys": gold,
            "sessions": {s: f"{qid}::{s}" for s in sessions}}


def U(*sessions):
    return [{"rank": i + 1, "unit_id": f"u{i}", "session_key": s, "score": 1.0 / (i + 1)}
            for i, s in enumerate(sessions)]


def rec(qid, units=None, state="valid"):
    return {"store_key": f"st_{qid}", "state": state, "units": units or []}


SESS = [f"s{i}" for i in range(12)]


def table2():
    return S.index_table([T("q1", ["s0"], SESS), T("q2", ["s1", "s2"], SESS, "temporal-reasoning")])


# --- metrics ---------------------------------------------------------------------------------------

def test_native_and_session_views_differ_with_known_values():
    # 10 units: s5 x9 then s0 (gold). Session view: [s5, s0] -> gold at rank 2.
    # Native view: gold at unit rank 10.
    units = U(*(["s5"] * 9 + ["s0"]))
    for i, u in enumerate(units):
        u["unit_id"] = f"u{i}"
    m = S.metrics(units, {"s0"})
    assert m["ndcg_session"] == pytest.approx(1 / math.log2(3))
    assert m["ndcg_native"] == pytest.approx(1 / math.log2(11))
    assert m["ndcg_session"] != m["ndcg_native"]


def test_repeated_session_gains_zero_at_repeat_in_native_view():
    m = S.metrics(U("s0", "s0", "s1"), {"s0", "s1"})
    ideal = 1 + 1 / math.log2(3)
    assert m["ndcg_native"] == pytest.approx((1 + 0 + 1 / math.log2(4)) / ideal)
    assert m["ndcg_session"] == pytest.approx((1 + 1 / math.log2(3)) / ideal)  # s1 moves to rank 2


def test_session_view_first_ten_sessions_and_missing_positions():
    units = U(*SESS)  # 12 distinct sessions, gold s11 beyond 10
    assert S.metrics(units, {"s11"})["ndcg_session"] == 0.0
    assert S.metrics(U("s3"), {"s3", "s4"})["ndcg_session"] == pytest.approx(1 / (1 + 1 / math.log2(3)))


def test_hit_and_recall():
    m = S.metrics(U("s1", "s9"), {"s1", "s2"})
    assert m["hit_session"] == 1.0 and m["recall_session"] == 0.5


# --- validation ------------------------------------------------------------------------------------

def test_duplicated_question_rejected():
    t = table2()
    with pytest.raises(S.ScoringError, match="duplicated"):
        S.validate_arm("M0", [rec("q1", U("s0")), rec("q1", U("s0")), rec("q2", U("s1"))], t)


def test_population_mismatch_rejected():
    with pytest.raises(S.ScoringError, match="population"):
        S.validate_arm("M0", [rec("q1", U("s0"))], table2())


def test_unit_from_another_question_rejected():
    t = S.index_table([T("q1", ["s0"], ["s0", "s1"]), T("q2", ["x0"], ["x0", "x1"])])
    with pytest.raises(S.ScoringError, match="another question"):
        S.validate_arm("M0", [rec("q1", U("x0")), rec("q2", U("x0"))], t)


def test_non_finite_score_and_bad_ranks_rejected():
    t = table2()
    bad = U("s0")
    bad[0]["score"] = float("nan")
    with pytest.raises(S.ScoringError, match="non-finite"):
        S.validate_arm("M0", [rec("q1", bad), rec("q2", U("s1"))], t)
    shuffled = U("s0", "s1")
    shuffled[0]["rank"], shuffled[1]["rank"] = 2, 1
    with pytest.raises(S.ScoringError, match="ranks"):
        S.validate_arm("M0", [rec("q1", shuffled), rec("q2", U("s1"))], t)


def test_failure_with_list_rejected_and_scored_zero_without():
    t = table2()
    with pytest.raises(S.ScoringError, match="carries a list"):
        S.validate_arm("M0", [rec("q1", U("s0"), "technical_failure"), rec("q2", U("s1"))], t)
    arm = S.validate_arm("M0", [rec("q1", state="technical_failure"), rec("q2", U("s1"))], t)
    sc = S.score_arm(arm, t)
    assert sc["st_q1"] == S.ZERO


def test_gold_outside_sessions_rejected():
    with pytest.raises(S.ScoringError):
        S.index_table([T("q1", ["zz"], ["s0"])])


# --- intervals and decisions -----------------------------------------------------------------------

def test_bootstrap_matches_protocol_formula():
    d = np.linspace(-0.2, 0.4, 37)
    rng = np.random.default_rng(42)
    idx = rng.integers(0, 37, size=(10_000, 37))
    lo, hi = np.percentile(d[idx].mean(axis=1), [2.5, 97.5], method="linear")
    assert S.bootstrap(d) == (pytest.approx(lo), pytest.approx(hi))
    assert S.bootstrap(d) == S.bootstrap(d)  # fresh rng each call


def test_family_bootstrap_averages_over_questions():
    d = np.array([1.0, 1.0, 0.0])
    fam = ["a", "a", "b"]
    lo, hi = S.bootstrap_families(d, fam)
    assert 0.0 <= lo <= hi <= 1.0
    # all-equal differences give a degenerate interval at that value
    assert S.bootstrap_families(np.array([0.2, 0.2, 0.2]), fam) == (pytest.approx(0.2), pytest.approx(0.2))


@pytest.mark.parametrize("lo,hi,direction,practical", [
    (0.04, 0.09, "higher", "practically important"),
    (0.01, 0.02, "higher", "below practical importance"),
    (0.01, 0.05, "higher", "a difference, of uncertain practical importance"),
    (-0.09, -0.04, "lower", "practically important"),
    (-0.02, -0.01, "lower", "below practical importance"),
    (-0.01, 0.02, "no difference shown", None),
])
def test_decision_rule(lo, hi, direction, practical):
    d = S.decide(lo, hi)
    assert d["direction"] == direction
    if practical:
        assert d["practical"] == practical
    else:
        assert "no equivalence claimed" in d["practical"]


def test_report_primary_and_not_executed_blocks_decision():
    t = table2()
    arms = {
        "N-3.11.3": [rec("q1", U("s0")), rec("q2", U("s1", "s2"))],
        "M0": [rec("q1", U("s5", "s0")), rec("q2", state="technical_failure")],
    }
    r = S.report(t, arms)
    main = r["primary"]["main"]
    assert main["computed"] and main["n"] == 2
    assert main["mean_b"] == pytest.approx((1 / math.log2(3) + 0.0) / 2)
    assert r["arms"]["M0"]["technical_failure_rate"] == 0.5
    assert r["primary"]["sensitivity"]["complete_pairs"]["n"] == 1
    assert r["exploratory"]["M0 - M0-off"]["computed"] is False

    arms["M0"][1] = rec("q2", state="not_executed")
    r2 = S.report(t, arms)
    assert r2["primary"]["decision"] == "no primary decision"


def test_non_abstention_subset():
    t = S.index_table([T("q1", ["s0"], SESS), T("q1_abs", ["s0"], SESS)])
    arms = {"N-3.11.3": [rec("q1", U("s0")), rec("q1_abs", U("s0"))],
            "M0": [rec("q1", U("s1", "s0")), rec("q1_abs", U("s0"))]}
    r = S.report(t, arms)
    assert r["primary"]["sensitivity"]["non_abstention_470"]["n"] == 1


def test_primary_uses_the_session_view_not_the_native_one():
    t = S.index_table([T("q1", ["s0"], SESS)])
    many = U(*(["s5"] * 9 + ["s0"]))  # session view: gold at 2; native view: gold at 10
    arms = {"N-3.11.3": [rec("q1", many)], "M0": [rec("q1", U("s7"))]}
    r = S.report(t, arms)
    assert r["primary"]["main"]["mean_a"] == pytest.approx(1 / math.log2(3))
    assert r["primary"]["sensitivity"]["native_view"]["mean_a"] == pytest.approx(1 / math.log2(11))


def test_ideal_dcg_caps_at_ten_gold():
    gold = {f"g{i}" for i in range(12)}
    units = U(*sorted(gold)[:10])
    assert S.metrics(units, gold)["ndcg_session"] == pytest.approx(1.0)
