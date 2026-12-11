"""Tests of §12 Amendment 1 (redaction by the package) with a stand-in redactor, no package needed: eligible
content = redact(raw), files keep the raw lines, layouts index the eligible text, the redaction gate passes
when the per-message and per-file redactions agree and stops when a span depends on the role prefix or crosses
a message boundary, and a redacted gold message delivered whole scores EC = ER = 1. The same three fixtures
run on the real package in test_arm_integration.py (BEAM_PKG)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import beam_core as bc  # noqa: E402
import parse_gold as pg  # noqa: E402
import redaction as rd  # noqa: E402
import scorer as sc  # noqa: E402
import stores as st  # noqa: E402

# Stand-in with the two shapes that matter in nox-mem's filter: an anywhere-pattern and a line-start pattern
# (the package's env-secret uses ^ with the m flag), plus a pattern that can cross a newline.
ANY = re.compile(r"\btok_[a-z0-9]{8,}\b")
LINE = re.compile(r"^DB_PASSWORD=\S{4,}", re.M)
CROSS = re.compile(r"BEGIN-SECRET[\s\S]*?END-SECRET")


def fake(texts):
    out = []
    for t in texts:
        n = 0
        for rx, rep in ((CROSS, "[R:cross]"), (ANY, "[R:tok]"), (LINE, "[R:env]")):
            t, k = rx.subn(rep, t)
            n += k
        out.append({"text": t, "count": n, "kinds": ["x"] if n else [], "utf8_changed": False})
    return out


def msg(i, content, role="user"):
    return {"id": i, "content": content, "role": role, "index": None}


def build(chat, redactor=fake):
    s = bc.canonical_stream(chat, redactor)
    stores = {a: st.build_store(s, a, "seed", "100K:1") for a in ("B", "C")}
    tables = {a: st.scorer_table(s, stores[a], []) for a in ("B", "C")}
    texts = {a: {f["key"]: f["text"] for f in stores[a]["files"]} for a in ("B", "C")}
    return s, stores, tables, texts


def test_secret_inside_one_message():
    chat = [[msg(0, "hello"), msg(1, "my key is tok_abcdefgh123 ok", "assistant")], [msg(2, "bye")]]
    s, stores, tables, texts = build(chat)
    assert [m.content for m in s.messages] == ["hello", "my key is [R:tok] ok", "bye"]
    assert [m.raw for m in s.messages][1] == "my key is tok_abcdefgh123 ok"
    assert [m.redactions for m in s.messages] == [0, 1, 0]
    # the files the ingest reads keep the raw text; the eligible text carries the marker
    b0 = stores["B"]["files"][0]
    assert "tok_abcdefgh123" in b0["text"] and "[R:tok]" in b0["eligible_text"]
    for arm in ("B", "C"):
        for f, tf in zip(stores[arm]["files"], tables[arm]["files"]):
            for l in f["layout"]:
                assert f["eligible_text"][l["start"]:l["start"] + l["length"]] == s.messages[l["pos"]].content
            assert st.eligible_file_text(tables[arm], tf) == f["eligible_text"]
    g = rd.gate(tables, texts, fake)
    assert g["pass"], g
    assert g["counts"]["redacted_messages"] == 1 and g["counts"]["C"]["markers"] == 1 and g["counts"]["B"]["markers"] == 1
    # a marker is eligible content of its message: it is in the denominator
    assert tables["C"]["messages"][1]["length"] == len("my key is [R:tok] ok")


def test_secret_at_the_start_of_a_content_line():
    # not the first line: "<role>: " precedes only the first line, so both arms redact the same span
    chat = [[msg(0, "set it:\nDB_PASSWORD=hunter22\nthen restart", "assistant")]]
    s, _, tables, texts = build(chat)
    assert s.messages[0].content == "set it:\n[R:env]\nthen restart"
    assert rd.gate(tables, texts, fake)["pass"]
    # the first line: redact(content) fires, redact("<role>: " + content) does not -> the gate stops
    chat = [[msg(0, "DB_PASSWORD=hunter22\nthen restart", "assistant"), msg(1, "ok")]]
    _, _, tables, texts = build(chat)
    g = rd.gate(tables, texts, fake)
    assert not g["pass"]
    assert g["mismatches"]["C_line"] and g["mismatches"]["C_file"] and g["mismatches"]["B_file"]


def test_span_crossing_a_message_boundary_stops():
    chat = [[msg(0, "BEGIN-SECRET a"), msg(1, "b END-SECRET", "assistant")]]
    _, _, tables, texts = build(chat)
    g = rd.gate(tables, texts, fake)
    assert not g["pass"] and g["mismatches"]["B_file"] and not g["mismatches"]["C_line"]


def test_utf8_change_stops():
    def utf8(texts):
        r = fake(texts)
        for x in r:
            x["utf8_changed"] = True
        return r
    _, _, tables, texts = build([[msg(0, "x")]])
    assert rd.gate(tables, texts, utf8)["mismatches"]["utf8_changed"]


def test_redacted_gold_delivered_whole_scores_one():
    chat = [[msg(0, "intro"), msg(1, "use tok_abcdefgh123 here", "assistant")]]
    s, stores, tables, _ = build(chat)
    f = stores["C"]["files"][1]
    chunk = f["eligible_text"].rstrip("\n")  # what the package persists for this C file: "assistant: use [R:tok] here"
    ivs = sc.origin_intervals(f["eligible_text"], f["layout"], [chunk])
    sc.validate_against_content(ivs[0], chunk, {1: s.messages[1].content})
    m = sc.question_metrics([1], {1: len(s.messages[1].content)}, ivs, [chunk])
    assert m["EC@4k"] == 1.0 and m["ER@4k"] == 1.0
    # the raw file text no longer aligns with what the package persists (the v2.1 failure, now avoided)
    try:
        sc.origin_intervals(f["text"], f["layout"], [chunk])
    except sc.IntegrityError:
        pass
    else:
        raise AssertionError("raw text should not align with the redacted chunk")


def test_empty_gold_content_uses_the_redacted_content():
    # a redactor that empties a message (as <private>...</private> stripping can) makes its question excluded
    def strip(texts):
        return [{"text": "" if t == "<private>x</private>" else t, "count": int(t == "<private>x</private>"), "kinds": [],
                 "utf8_changed": False} for t in texts]
    row = {"conversation_id": "1", "chat": [[msg(0, "<private>x</private>"), msg(1, "y", "assistant")]],
           "probing_questions": repr({"information_extraction": [{"question": "q", "source_chat_ids": [0]},
                                                                  {"question": "q2", "source_chat_ids": [1]}]})}
    qs, _, _ = pg.parse_conversation("100K", row, strip)
    assert [q["status"] for q in qs] == ["empty_gold_content", "eligible"]
    qs, _, _ = pg.parse_conversation("100K", row)
    assert [q["status"] for q in qs] == ["eligible", "eligible"]


def test_identity_redactor_changes_nothing():
    chat = [[msg(0, "tok_abcdefgh123")]]
    s = bc.canonical_stream(chat, rd.identity_redactor)
    assert s.messages[0].content == s.messages[0].raw == "tok_abcdefgh123"
    assert s.counts["redacted_messages"] == 0
