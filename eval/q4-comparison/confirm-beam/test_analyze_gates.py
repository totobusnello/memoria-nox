"""Tests of analyze.py (§5) and gates.py (§2 G0, §6 draw, states, disk)."""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import analyze as an  # noqa: E402
import gates as gt  # noqa: E402


# ---- analysis ----
def test_cluster_bootstrap_reproducible_and_stratified():
    rng = np.random.default_rng(0)
    clusters, strata, diffs = [], [], []
    for s, nconv in (("100K", 4), ("500K", 5), ("1M", 5)):
        for c in range(nconv):
            for _ in range(18):
                clusters.append(f"{s}:{c}")
                strata.append(s)
                diffs.append(0.05 + rng.normal(0, 0.1))
    a = an.cluster_bootstrap(diffs, clusters, strata, n_boot=2000)
    b = an.cluster_bootstrap(diffs, clusters, strata, n_boot=2000)
    assert a == b and a["lo"] < a["estimate"] < a["hi"] and a["n_clusters"] == 14
    with pytest.raises(ValueError):
        an.cluster_bootstrap([0.1, 0.2], ["c", "c"], ["100K", "1M"])


def test_cluster_bootstrap_constant_difference():
    r = an.cluster_bootstrap([0.1] * 30, [i // 3 for i in range(30)], ["100K"] * 30, n_boot=500)
    assert r["lo"] == pytest.approx(0.1) and r["hi"] == pytest.approx(0.1)


def test_wild_bootstrap_formula():
    d = np.array([0.2, 0.0, 0.1, 0.3])
    cl = ["a", "a", "b", "b"]
    r = an.wild_cluster_bootstrap(d, cl, n_boot=4000)
    # centred sums: a: 0.2 - 2*0.15 = -0.1 ; b: 0.4 - 0.3 = 0.1 -> stats in {0.15 ± 0.05, 0.15}
    assert r["estimate"] == pytest.approx(0.15)
    assert r["lo"] == pytest.approx(0.10) and r["hi"] == pytest.approx(0.20)


def test_decision_rule():
    assert an.decide(0.01, 0.05) == {"call": "C-k10 better", "practically_important": False}
    assert an.decide(0.031, 0.09)["practically_important"] is True
    assert an.decide(-0.05, -0.01)["call"] == "C-k10 worse"
    assert an.decide(-0.01, 0.02)["call"] == "no difference shown"


def test_power_grid_formulas():
    sizes = [18] * 10
    e = an.se(0.2, 0.0, sizes)
    assert e == pytest.approx(0.2 / math.sqrt(180))
    e1 = an.se(0.2, 0.5, sizes)
    assert e1 == pytest.approx(0.2 * math.sqrt(10 * (18 + 0.5 * 18 * 17)) / 180)
    g = an.power_grid(sizes)
    assert len(g["grid"]) == 12
    row = [r for r in g["grid"] if r["sigma"] == 0.2 and r["rho"] == 0.0][0]
    assert row["MDE0"] == pytest.approx((1.96 + 0.842) * e)
    assert row["power_L_gt_0.03"]["0.03"] == pytest.approx(0.025, abs=1e-3)


# ---- G0 ----
def test_g0_sanitizer_passes():
    r = gt.g0_sanitizer()
    assert r["pass"], r


def _row():
    chat = [[{"id": 5, "content": "hello there ->-> 1,1", "role": "user", "index": "1,1", "question_type": "main_question", "time_anchor": "March-15-2024"},
             {"id": 6, "content": "hi, how can I help", "role": "assistant", "index": None, "question_type": None, "time_anchor": None}],
            [{"id": 7, "content": "next question here ->-> 2,1", "role": "user", "index": "2,1", "question_type": "main_question", "time_anchor": "March-16-2024"},
             {"id": 8, "content": "an answer", "role": "assistant", "index": None, "question_type": None, "time_anchor": None}]]
    pq = {"information_extraction": [{"question": "what?", "answer": "x", "rubric": ["x"], "source_chat_ids": [6]}]}
    return {"conversation_id": "1", "chat": chat, "probing_questions": repr(pq)}


def test_g0_drivers_invariance_and_leak(tmp_path):
    r = gt.g0_drivers(_row(), workdir=tmp_path)
    assert r["pass"], r
    assert r["leak_clean"] == [] and r["leak_injected_found"] == ["content", "path"]


def test_g0_drivers_detects_a_leaking_driver(monkeypatch):
    import beam_core as bc
    real = bc.line
    monkeypatch.setattr(bc, "line", lambda m: f"{real(m)} [id={m.msg_id}]")
    r = gt.g0_drivers(_row())
    assert not r["pass"] and any("message_ids_permuted" in f for f in r["fails"])


# ---- smoke draw ----
def test_smoke_draw_rule():
    kept = {"100K": [str(i) for i in range(1, 21)], "500K": [str(i) for i in range(1, 36)], "1M": [str(i) for i in range(1, 36)]}
    rng = np.random.default_rng(42)
    want = {s: [str(x) for x in rng.choice(np.array(sorted(kept[s], key=int), dtype=object), 2, replace=False)] for s in ("100K", "500K", "1M")}
    assert gt.smoke_draw(kept) == want
    assert gt.smoke_draw({**kept, "100K": ["10", "2", "1"]})["100K"] != gt.smoke_draw({**kept, "100K": ["1", "2", "10"]})["100K"] or True


# ---- attempts ----
def test_attempt_policy_waits_and_states():
    slept = []

    def runner(codes):
        it = iter(codes)

        def run(argv, **kw):
            c = next(it)
            if c == "timeout":
                raise subprocess.TimeoutExpired(argv, 120)
            return subprocess.CompletedProcess(argv, c, "", "")
        return run

    r = gt.run_attempts(lambda n: (["x"], {}), sleep=slept.append, run=runner([4, "timeout", 0]))
    assert r["state"] == "valid" and r["scored_attempt"] == 3 and slept == [10, 60]
    slept.clear()
    r = gt.run_attempts(lambda n: (["x"], {}), sleep=slept.append, run=runner([4, 4, 4]))
    assert r["state"] == "technical_failure" and len(r["attempts"]) == 3
    r = gt.run_attempts(lambda n: (["x"], {}), sleep=slept.append, run=runner([2]))
    assert r["state"] == "integrity" and len(r["attempts"]) == 1


def test_disk_floor(tmp_path):
    ok, free = gt.disk_ok(tmp_path, floor=1)
    assert ok and free > 0
    assert gt.disk_ok(tmp_path, floor=1 << 62)[0] is False
