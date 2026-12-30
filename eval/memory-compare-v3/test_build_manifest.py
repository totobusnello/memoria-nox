import json

from build_manifest import CATEGORIES, allocate, build, traverse


def history(tid, question, messages):
    return {"tid": tid, "message_list": messages, "QA": {"question": question, "target_step_id": [0]}}


def test_opened_and_category_exclusions_and_no_text():
    short = traverse({"simple": {"roles": [history(1, "secret-a", ["m"]), history(1, "secret-b", ["m"])]},
                      "lowlevel_rec": {"movie": [history(2, "secret-c", ["n"])]}})
    opened = {"long.json": (traverse({"simple": {"roles": [history(1, "secret-a", ["x"])]}}), [0])}
    out = build(short, opened, sample=1)
    assert [r["id"] for r in out["retained"]] == [1]
    assert out["flow"]["excluded"] == {"opened": 1, "category": 1}
    assert out["flow"]["opened_unmatched"] == 0
    assert out["retained"][0]["shares_messages_with_opened"] is True
    assert "secret" not in json.dumps(out)


def test_an_opened_question_text_excludes_under_another_tid():
    short = traverse({"simple": {"roles": [history(3, "secret-a", ["m"]), history(1, "secret-b", ["n"])]}})
    opened = {"long.json": (traverse({"simple": {"roles": [history(1, "secret-a", ["x"])]}}), [0])}
    out = build(short, opened, sample=1)
    assert [(e["id"], e["reason"]) for e in out["excluded"]] == [(0, "opened_question")]
    assert [r["id"] for r in out["retained"]] == [1]
    assert out["flow"]["retained_sharing_tid_with_opened"] == 1


def test_allocation_sums_to_total_and_is_stable():
    counts = {c: n for c, n in zip(CATEGORIES, (95, 92, 91, 93, 94, 90, 96))}
    quota = allocate(counts, 200)
    assert sum(quota.values()) == 200
    assert quota == allocate(counts, 200)
