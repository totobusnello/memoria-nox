"""Offline tests of the v3 pilot pieces: no network, no dataset.   run: python3 -m pytest -q test_arms.py"""
import copy
import json
import pathlib

import pytest

import common
import meter
import verify_pilot

MANIFEST = json.loads((pathlib.Path(__file__).parent / "manifest.json").read_text())


def test_pilot_uses_development_histories_only():
    common.check_development(common.PILOT_IDS, MANIFEST)
    with pytest.raises(SystemExit):
        common.check_development([MANIFEST["retained"][0]["id"]], MANIFEST)
    with pytest.raises(SystemExit):
        common.check_development([10 ** 6], MANIFEST)


def test_ranked_turns_expands_dedupes_and_cuts():
    results = [{"turns": [5, 2]}, {"turns": [2]}, {"turns": list(range(100, 120))}]
    assert common.ranked_turns(results) == [2, 5] + list(range(100, 108))


def test_meter_reads_usage_and_sizes_without_keeping_text():
    llm = meter.describe("api.openai.com", "/v1/chat/completions", b'{"model":"gpt-5.4-mini"}', json.dumps(
        {"usage": {"prompt_tokens": 100, "completion_tokens": 7, "prompt_tokens_details": {"cached_tokens": 40}}}).encode())
    assert (llm["kind"], llm["in"], llm["cached"], llm["out"]) == ("llm", 100, 40, 7)
    emb = meter.describe("generativelanguage.googleapis.com", "/v1beta/models/gemini-embedding-001:batchEmbedContents",
                         json.dumps({"requests": [{"content": {"parts": [{"text": "abcd"}]}}] * 2}).encode(), b"{}")
    assert (emb["kind"], emb["chars"], emb["model"]) == ("embed", 8, "gemini-embedding-001")
    assert "abcd" not in json.dumps(emb)
    assert common.call_cost({**llm, "status": 200}, 4) == pytest.approx(60 * 0.75e-6 + 40 * 0.075e-6 + 7 * 4.5e-6)
    assert common.call_cost({**llm, "status": 429}, 4) == 0


def good():
    def arm(name):
        return {"turns": 3, "turns_processed": 3, "store": {"records": 3, "turns_with_record": 3, "chunks_without_vector": 0},
                "ingest": {"calls": 3, "embed_calls": 3, "llm_calls": 3 if name == "MN" else 0},
                "search": {"calls": 2, "queries": {k: {"ranked_turns": [1], "max_leg_score": {
                    "dense": 0.5, "lexical": 0.2, "entity": 0.1 if name == "MN" else 0}} for k in ("question", "probe")}}}
    return {"histories": {str(h): {"turns": 3, "arms": {a: arm(a) for a in common.ARMS}} for h in common.PILOT_IDS}}


def test_good_pilot_passes():
    assert verify_pilot.problems(good()) == []


@pytest.mark.parametrize("arm,change", [
    ("N", lambda r: r["store"].update(records=2)),
    ("M0", lambda r: r["store"].update(turns_with_record=2)),
    ("M0", lambda r: r["ingest"].update(calls=0)),
    ("MN", lambda r: r["search"].update(calls=0)),
    ("MN", lambda r: [q["max_leg_score"].update(entity=0) for q in r["search"]["queries"].values()]),
    ("N", lambda r: [q["max_leg_score"].update(lexical=0) for q in r["search"]["queries"].values()]),
    ("N", lambda r: r["search"]["queries"]["question"].update(ranked_turns=[])),
    ("MN", lambda r: r.update(turns_processed=2)),
])
def test_each_failure_is_reported(arm, change):
    pilot = copy.deepcopy(good())
    change(pilot["histories"][str(common.PILOT_IDS[2])]["arms"][arm])
    assert verify_pilot.problems(pilot)


def test_missing_arm_is_reported():
    pilot = good()
    del pilot["histories"][str(common.PILOT_IDS[0])]["arms"]["MN"]
    assert verify_pilot.problems(pilot) == [f"h{common.PILOT_IDS[0]} MN: missing"]
