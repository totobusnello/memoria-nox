"""Tests of beam_core, parse_gold and stores (PROTOCOL.md §2)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import beam_core as bc  # noqa: E402
import parse_gold as pg  # noqa: E402
import stores as st  # noqa: E402


def msg(i, content, role="user", index=None, qt=None, ta=None):
    return {"id": i, "content": content, "role": role, "index": index, "question_type": qt, "time_anchor": ta}


def row(chat, questions, cid="1"):
    return {"conversation_id": cid, "chat": chat, "probing_questions": repr(questions)}


# ---- normalization ----
def test_normalize_and_words():
    assert bc.normalize("  Ｈello  World\n\tX ") == "hello world x"
    assert bc.words("it's a self-made test, ok?") == ["it", "s", "a", "self", "made", "test", "ok"]


# ---- sanitizer ----
@pytest.mark.parametrize("content,index,want,kind", [
    ("abc ->-> 1,1", "1,1", "abc", "own"),
    ("abc ->-> 1,2", "1,1", "abc", "divergent"),
    ("abc ->-> 1,2", None, "abc", "divergent"),
    ("abc ->->1,1  \n", "1,1", "abc", "own"),
    ("abc", "1,1", "abc", None),
    ("x ->-> 1,1 y", "1,1", "x ->-> 1,1 y", None),
])
def test_sanitize(content, index, want, kind):
    assert bc.sanitize(content, index) == (want, kind)


def test_eligible_line_endings():
    assert bc.eligible("a\r\nb\rc\n") == "a\nb\nc\n"


# ---- grammar ----
def test_grammar_fixtures():
    assert bc.distinct(bc.parse_gold([66, 66, 12])) == [66, 12]  # the duplicated 66
    assert bc.distinct(bc.parse_gold([116, 118, [118, 120]])) == [116, 118, 120]  # repeated 118, nested list
    assert bc.parse_gold([0]) == [0]  # id 0 is valid
    for k1, k2 in (("first_statement", "second_statement"), ("first_event", "second_event"), ("original_info", "updated_info")):
        assert bc.parse_gold({k1: [3], k2: [5, 3]}) == [3, 5, 3]
    assert bc.parse_gold("[1, 2]") == [1, 2]  # JSON literal
    assert bc.parse_gold("[1, [2, 3]]") == [1, 2, 3]
    assert bc.parse_gold([]) == []


@pytest.mark.parametrize("bad", [bc.ABSENT, None, True, 1.5, "66", "{'a': 1}", {"other_key": [1]}, [1, None], {"first_event": "x"}])
def test_grammar_unknown_shape_stops(bad):
    with pytest.raises(bc.UnknownShape):
        bc.parse_gold(bad)


# ---- parse gate ----
def _conv():
    chat = [[msg(0, "u0 ->-> 1,1", "user", "1,1", "main_question", "March-15-2024"), msg(1, "a1", "assistant")],
            [msg(2, "u2", "user", "2,1", "main_question", "March-16-2024"), msg(3, "", "assistant"), msg(4, "dup", "user"),
             msg(4, "dup2", "assistant")]]
    qs = {"abstention": [{"question": "q?", "rubric": []}],
          "information_extraction": [{"question": "q1", "source_chat_ids": [0]}, {"question": "q2", "source_chat_ids": []}],
          "event_ordering": [{"question": "q3", "source_chat_ids": [9]}, {"question": "q4", "source_chat_ids": [4]}],
          "summarization": [{"question": "q5", "source_chat_ids": [3]}, {"question": "q6"},
                            {"question": "q8", "source_chat_ids": None}],
          "knowledge_update": [{"question": "q7", "source_chat_ids": {"original_info": [0], "updated_info": [2, 0]}}]}
    return row(chat, qs)


def test_parse_conversation_reasons():
    qs, review, counts = pg.parse_conversation("100K", _conv())
    st_ = {q["qid"]: q["status"] for q in qs}
    assert st_["100K:1:information_extraction:0"] == "eligible"
    assert st_["100K:1:information_extraction:1"] == "empty_gold"
    assert st_["100K:1:event_ordering:0"] == "missing_gold_id"
    assert st_["100K:1:event_ordering:1"] == "ambiguous_gold_id"
    assert st_["100K:1:summarization:0"] == "empty_gold_content"
    assert st_["100K:1:summarization:1"] == "missing_gold_field"  # §12 Amendment 1: excluded, no stop
    assert st_["100K:1:summarization:2"] == "review"  # any other unknown shape still stops the build
    assert st_["100K:1:knowledge_update:0"] == "eligible"
    ku = [q for q in qs if q["qid"] == "100K:1:knowledge_update:0"][0]
    assert ku["gold"] == [0, 2] and ku["gold_pos"] == [0, 2]
    assert not any(q["type"] == "abstention" for q in qs)
    assert [r["qid"] for r in review] == ["100K:1:summarization:2"]
    assert "gold" not in [q for q in qs if q["qid"] == "100K:1:summarization:1"][0]
    assert counts["marker_own"] == 1 and counts["anchor_blocks_absent"] == 0


def test_parse_rows_decision():
    rows = {s: [] for s in bc.SPLITS}
    rows["100K"] = [_conv()]
    res = pg.parse_rows(rows)
    assert res["decision"] == "structural_failure"  # counts differ from the protocol's 20/35/35
    assert res["review"][0]["reason"] == "value of type NoneType"
    assert res["counts"]["by_status"]["missing_gold_field"] == 1


# ---- canonical stream and layouts ----
def _stream():
    chat = [[msg(10, "hello ->-> 1,1", "user", "1,1"), msg(11, "line1\r\nline2", "assistant")],
            [msg(12, "next", "user", "2,1")]]
    return bc.canonical_stream(chat)


def test_stream_and_files():
    s = _stream()
    assert [m.content for m in s.messages] == ["hello", "line1\nline2", "next"]
    fb = bc.files_for(s, "B", "seed", "store")
    assert [f["text"] for f in fb] == ["user: hello\nassistant: line1\nline2\n", "user: next\n"]
    for f in fb:
        assert f["eligible_text"] == f["text"]  # no redactor: eligible = raw
        for l in f["layout"]:
            assert f["eligible_text"][l["start"]:l["start"] + l["length"]] == s.messages[l["pos"]].content
    fc = bc.files_for(s, "C", "seed", "store")
    assert len(fc) == 3 and fc[1]["text"] == "assistant: line1\nline2\n"
    assert len({f["key"] for f in fb + fc}) == 5 and all(len(f["key"]) == 12 for f in fb + fc)


def test_store_written_holds_no_ids(tmp_path):
    s = _stream()
    store = st.build_store(s, "C", "seed", "100K:7")
    d = st.write_store(tmp_path, store)
    meta = json.loads((d / "store.json").read_text())
    assert set(meta) == {"store_key", "arm_store", "order", "ingest_sha256"}
    texts = "".join(p.read_text() for p in (d / "ws" / "corpus").iterdir())
    assert "->->" not in texts and "100K" not in str(d) and "100K" not in texts
