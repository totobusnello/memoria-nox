"""Tests of the blind input builder (PROTOCOL.md §2, G0 and the G4 fixtures (i)-(iii))."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_input as B  # noqa: E402


def toy() -> list[dict]:
    def sess(*turns):
        return [{"role": r, "content": c, **({"has_answer": True} if h else {})} for r, c, h in turns]

    return [
        {
            "question_id": "q2", "question_type": "multi-session", "question": "Where did I go?",
            "question_date": "2023/06/01", "answer": "Paris",
            "answer_session_ids": ["answer_a1"],
            "haystack_session_ids": ["sharegpt_x", "answer_a1", "ultrachat_y", "sharegpt_x"],
            "haystack_dates": ["2023/05/01", "2023/05/02", "2023/05/03", "2023/05/04"],
            "haystack_sessions": [
                sess(("user", "hello", False), ("assistant", "hi\nthere", False)),
                sess(("system", "sys", False), ("user", "I went to Paris", True), ("assistant", "  ", False)),
                sess(("user", "def f(answer_start): pass", False)),
                sess(("user", "duplicate of x, must be dropped", False)),
            ],
        },
        {
            "question_id": "q1_abs", "question_type": "single-session-user", "question": "What car?",
            "question_date": "2023/06/02", "answer": "none",
            "answer_session_ids": ["answer_b1"],
            "haystack_session_ids": ["answer_b1", "e3c4aa01"],
            "haystack_dates": ["2023/04/01", "2023/04/02"],
            "haystack_sessions": [sess(("user", "I like cars", True)), sess(("user", "weather", False))],
        },
    ]


def test_order_keys_and_dedup():
    arm, table = B.build(toy())
    assert [t["question_id"] for t in table] == ["q1_abs", "q2"]  # ascending question_id
    q2 = table[1]
    assert len(q2["sessions"]) == 3  # sharegpt_x kept once (first occurrence)
    assert sorted(q2["sessions"].values()) == ["q2::answer_a1", "q2::sharegpt_x", "q2::ultrachat_y"]
    keys = [s["key"] for q in arm for s in q["sessions"]] + [q["store_key"] for q in arm]
    assert len(keys) == len(set(keys)) and all(len(k) == 12 for k in keys)
    assert table[0]["base_id"] == "q1" and table[1]["base_id"] == "q2"
    gold = [k for k, v in q2["sessions"].items() if v == "q2::answer_a1"]
    assert q2["gold_keys"] == gold


def test_turn_filter_and_allow_list():
    arm, _ = B.build(toy())
    assert B.check_arm_schema(arm) == []
    q2 = arm[1]
    by_first = {s["turns"][0]["content"]: s for s in q2["sessions"]}
    paris = by_first["I went to Paris"]
    assert paris["turns"] == [{"role": "user", "content": "I went to Paris"}]  # system and blank dropped
    assert "has_answer" not in json.dumps(arm)


def test_deterministic():
    a1, t1 = B.build(toy())
    a2, t2 = B.build(list(reversed(toy())))
    assert B.dumps(a1) == B.dumps(a2) and B.dumps(t1) == B.dumps(t2)


def test_g4_i_relabelling_leaves_arm_input_identical():
    base = toy()
    relabelled = copy.deepcopy(base)
    for q in relabelled:  # change session ids, flags and gold, keep texts and dates
        ren = {sid: f"zz{i}_{sid[::-1]}" for i, sid in enumerate(dict.fromkeys(q["haystack_session_ids"]))}
        q["haystack_session_ids"] = [ren[s] for s in q["haystack_session_ids"]]
        q["answer_session_ids"] = [ren[s] for s in q["answer_session_ids"]]
        for s in q["haystack_sessions"]:
            for t in s:
                t.pop("has_answer", None)
    arm_a, _ = B.build(base)
    arm_b, _ = B.build(relabelled)
    assert B.dumps(arm_a) == B.dumps(arm_b)


def test_g4_ii_answer_start_in_text_passes():
    arm, _ = B.build(toy())
    forb = B.forbidden_ids(toy())
    payload = {"data": "def f(answer_start): pass", "session_key": arm[1]["sessions"][0]["key"], "role": "user"}
    assert B.find_leaks(payload, forb, text_fields=frozenset({"data"})) == []


def test_g4_iii_injected_id_fails():
    arm, _ = B.build(toy())
    forb = B.forbidden_ids(toy())
    assert B.find_leaks({"session_key": "answer_a1"}, forb)
    assert B.find_leaks({"meta": {"src": "corpus/q2::sharegpt_x.md"}}, forb)
    assert B.find_leaks({"x": [{"has_answer": True}]}, forb)
    assert B.find_leaks({"path": "corpus/e3c4aa01.md"}, forb)


def test_renderers():
    s = {"date": "2023/05/02", "turns": [{"role": "user", "content": "a\nb\rc"}, {"role": "assistant", "content": "ok"}]}
    assert B.session_text(s) == "[date=2023/05/02]\nuser: a b c\nassistant: ok"
    assert B.m0_turn_content(s, s["turns"][0]) == "[date=2023/05/02] a\nb\rc"


def test_g0_rejects_wrong_file(tmp_path):
    f = tmp_path / "x.json"
    f.write_text(json.dumps(toy()))
    assert B.main(["--data", str(f), "--out", str(tmp_path / "o")]) == 1
