"""Arm B on synthetic turns (needs rank-bm25, pinned in requirements-v3.txt).   run: python3 -m pytest -q test_bm25.py"""
import json
import subprocess
import sys
from pathlib import Path

import bm25_arm
import common
import run_full
import score

HERE = Path(__file__).resolve().parent
DOCS = ["User: the garden has roses\nAgent: noted"] + [f"User: filler number {i}\nAgent: ok" for i in range(20)] \
    + ["User: Marta adopted a GREYHOUND, Marta says\nAgent: a greyhound"]


def test_defaults_of_the_library_and_the_declared_tokenizer():
    config = bm25_arm.config()
    assert (config["library"], config["k1"], config["b"], config["epsilon"]) == ("rank-bm25 0.2.2", 1.5, 0.75, 0.25)
    # no stemming, no stopword list
    assert bm25_arm.tokens("The Dogs, the dog's café-bar!") == ["the", "dogs", "the", "dog", "s", "café", "bar"]


def test_ranks_by_bm25_returns_only_matches_cut_at_ten():
    order = [i for i, _ in bm25_arm.rank(DOCS, "Which greyhound did Marta adopt?")[0]]
    assert order == [21]  # one turn shares a token; nothing is filled in up to ten
    every = bm25_arm.rank(DOCS, "filler agent")[0]
    assert len(every) == common.TOP_K and [i for i, _ in every] == list(range(1, 11))  # ties: the earlier turn
    assert bm25_arm.rank(DOCS, "zebra")[0] == []


def test_the_adapter_output_is_read_by_the_driver_and_the_scorer(tmp_path):
    (tmp_path / "docs.json").write_text(json.dumps(DOCS))
    (tmp_path / "queries.json").write_text(json.dumps([{"qkey": "question", "query": "Marta greyhound"}]))
    out = {}
    for step, flag, data in (("ingest", "--docs", "docs.json"), ("search", "--queries", "queries.json")):
        subprocess.run([sys.executable, str(HERE / "bm25_arm.py"), step, "--store", str(tmp_path / "store"), "--out",
                        str(tmp_path / f"{step}.json"), flag, str(tmp_path / data)], check=True)
        out[step] = json.loads((tmp_path / f"{step}.json").read_text())
    assert run_full.unit_flags("B", out["ingest"], out["search"]) == []
    meta = {"id": 0, "tid": 0, "category": "simple", "gold": [21], "turns": len(DOCS)}
    row = score.question_row(meta, "B", [], out["ingest"], out["search"])
    assert (row["ranked_turns"], row["ndcg10"], row["recall10"]) == ([21], 1.0, 1.0)


def test_the_driver_rotates_b_with_the_other_arms():
    manifest = {"retained": [{"id": i} for i in range(24)], "sample_ids": list(range(0, 24, 2))}
    plan = run_full.arm_order(manifest)
    assert all("B" in arms for _, arms in plan)
    for size in (3, 4):
        for position in range(size):
            at = [arms[position] for _, arms in plan if len(arms) == size]
            assert {at.count(arm) for arm in set(at)} == {12 // size}
