"""Scorer fixtures of PROTOCOL.md §4 (renderer, eligible content, origin map, EC/ER/Hit/nDCG, strata,
ER ceiling). Chunks here are built the way nox-mem 3.11.6's chunkMarkdown() builds them (trim, sub-chunks
re-joined with a blank line, small sections appended with a blank line); test_arm_integration.py checks the
same map against the package's real ingest."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import beam_core as bc  # noqa: E402
import scorer as sc  # noqa: E402


def mk(messages, arm="C"):
    """messages: [(role, content)] in one block -> stream, files."""
    chat = [[{"id": i, "content": c, "role": r, "index": None} for i, (r, c) in enumerate(messages)]]
    s = bc.canonical_stream(chat)
    return s, bc.files_for(s, arm, "seed", "store")


def unit_maps(files, chunks_per_file):
    """chunk text -> intervals, for hand-made chunks of each file (validated)."""
    out = []
    for f, chunks in zip(files, chunks_per_file):
        out.append(list(zip(chunks, sc.origin_intervals(f["text"], f["layout"], chunks))))
    return out


def metrics(stream, gold, units):
    lengths = {m.pos: len(m.content) for m in stream.messages}
    return sc.question_metrics(gold, lengths, [iv for _, iv in units], [t for t, _ in units])


def test_user_x_whole_gives_one():
    s, files = mk([("user", "X marks the spot")])
    (u,) = unit_maps(files, [["user: X marks the spot"]])[0:1]
    m = metrics(s, [0], u)
    assert m["EC@4k"] == 1.0 and m["ER@4k"] == 1.0 and m["Hit@4k"] == 1.0 and m["nDCG@10"] == 1.0


def test_empty_gold_content_rejected():
    s, files = mk([("user", "")])
    with pytest.raises(ValueError):
        sc.question_metrics([0], {0: 0}, [[]], ["user: "])


def test_message_over_4k_and_split_across_units():
    body = ("word " * 1200).strip()  # 5,999 characters
    s, files = mk([("assistant", body)])
    t = files[0]["text"].rstrip("\n")
    c1, c2 = t[:3000].rstrip(), t[3000:].strip()
    units = unit_maps(files, [[c1, c2]])[0]
    m1 = metrics(s, [0], units[:1])
    assert m1["EC@4k"] == pytest.approx((len(c1) - len("assistant: ")) / len(body))
    m2 = metrics(s, [0], units)  # both units: the second is cut at the 4k budget
    delivered = 4000 - len(c1) - 2
    assert m2["EC@4k"] == pytest.approx((len(c1) - len("assistant: ") + delivered) / len(body))
    assert m2["ER@4k"] == 0.0 and m2["EC@8k"] == pytest.approx(1.0, abs=2 / len(body))
    assert m2["EC@4k_by_stratum"].keys() == {"gt4k"}


def test_overlap_consumes_budget_covers_once():
    s, files = mk([("user", "alpha beta gamma delta")])
    t = "user: alpha beta gamma delta"
    units = unit_maps(files, [[t]])[0]
    m = metrics(s, [0], units + units)  # the same unit delivered twice
    assert m["EC@4k"] == 1.0
    lay = sc.render([t, t], 40)
    assert lay[1] == (1, len(t) + 2, 40 - len(t) - 2)


def test_repeated_text_inside_one_block_credited_by_origin():
    # B: two messages with identical content; the delivered chunk holds only the second one.
    s, files = mk([("user", "same words here"), ("assistant", "same words here")], arm="B")
    t = files[0]["text"]
    c1, c2 = "user: same words here", "assistant: same words here"
    units = unit_maps(files, [[c1, c2]])[0]
    m_first = metrics(s, [0], units[1:])
    m_second = metrics(s, [1], units[1:])
    assert m_first["EC@4k"] == 0.0 and m_second["EC@4k"] == 1.0
    assert t.count("same words here") == 2


def test_identical_content_in_non_gold_message_gets_no_credit():
    s, files = mk([("user", "the answer is 42"), ("user", "the answer is 42")])
    units = unit_maps(files, [["user: the answer is 42"], ["user: the answer is 42"]])
    m = metrics(s, [0], units[1])
    assert m["EC@4k"] == 0.0 and m["Hit@4k"] == 0.0


def test_crlf_normalized_both_sides():
    s, files = mk([("user", "one\r\ntwo\rthree")])
    assert s.messages[0].content == "one\ntwo\nthree"
    units = unit_maps(files, [["user: one\ntwo\nthree"]])[0]
    assert metrics(s, [0], units)["EC@4k"] == 1.0


def test_role_prefix_consumes_budget_without_origin():
    s, files = mk([("assistant", "x" * 100)])
    units = unit_maps(files, [["assistant: " + "x" * 100]])[0]
    lengths = {0: 100}
    cov = sc.covered([iv for _, iv in units], [t for t, _ in units], 50)
    assert len(cov[0]) == 50 - len("assistant: ")
    assert sc.question_metrics([0], lengths, [iv for _, iv in units], [t for t, _ in units])["EC@4k"] == 1.0


def test_emoji_at_budget_boundary():
    content = "a" * 3993 + "😀" + "b" * 10
    s, files = mk([("user", content)])
    t = "user: " + content
    units = unit_maps(files, [[t]])[0]
    m = metrics(s, [0], units)
    # budget 4000 code points: "user: " (6) + 3993 "a" + the emoji = exactly 4000
    assert sc.render([t], 4000) == [(0, 0, 4000)]
    assert m["EC@4k"] == pytest.approx(3994 / len(content))


def test_duplicate_gold_id_counts_once():
    s, files = mk([("user", "first message"), ("user", "second message")])
    units = unit_maps(files, [["user: first message"], ["user: second message"]])
    gold = bc.distinct([0, 0])
    assert metrics(s, gold, units[0])["EC@4k"] == 1.0


def test_sanitized_content_is_the_denominator():
    chat = [[{"id": 0, "content": "real text ->-> 1,1", "role": "user", "index": "1,1"}]]
    s = bc.canonical_stream(chat)
    files = bc.files_for(s, "C", "seed", "store")
    assert files[0]["text"] == "user: real text\n"
    units = unit_maps(files, [["user: real text"]])[0]
    assert metrics(s, [0], units)["EC@4k"] == 1.0


def test_swapped_origin_detected():
    s, files = mk([("user", "apple pie"), ("user", "banana split")], arm="B")
    with pytest.raises(sc.IntegrityError):
        sc.origin_intervals(files[0]["text"], files[0]["layout"], ["user: banana split", "user: apple pie"])
    ivs = sc.origin_intervals(files[0]["text"], files[0]["layout"], ["user: apple pie\nuser: banana split"])[0]
    contents = {0: "apple pie", 1: "banana split"}
    sc.validate_against_content(ivs, "user: apple pie\nuser: banana split", contents)
    swapped = [sc.Interval(iv.c_start, iv.c_end, 1 - iv.msg, iv.m_start) for iv in ivs]
    with pytest.raises(sc.IntegrityError):
        sc.validate_against_content(swapped, "user: apple pie\nuser: banana split", contents)


def test_chunker_inserted_separators_have_no_origin():
    # chunkMarkdown appends a section under 20 words to the previous chunk with "\n\n"
    s, files = mk([("user", "intro words here"), ("assistant", "## Head\nshort part")], arm="B")
    chunk = "user: intro words here\n\n## Head\nshort part"
    assert files[0]["text"] == "user: intro words here\nassistant: ## Head\nshort part\n"
    with pytest.raises(sc.IntegrityError):  # "assistant: " is in the file but missing from this chunk
        sc.origin_intervals(files[0]["text"], files[0]["layout"], [chunk])
    s2, f2 = mk([("user", "intro words here\n## Head\nshort part")], arm="C")
    ivs = sc.origin_intervals(f2[0]["text"], f2[0]["layout"], ["user: intro words here\n\n## Head\nshort part"])[0]
    m = sc.question_metrics([0], {0: len(s2.messages[0].content)}, [ivs], ["user: intro words here\n\n## Head\nshort part"])
    assert m["EC@4k"] == 1.0


def test_redaction_placeholder_is_an_integrity_failure():
    s, files = mk([("user", "my key is " + "sk-" + "x" * 32)])
    with pytest.raises(sc.IntegrityError):
        sc.origin_intervals(files[0]["text"], files[0]["layout"], ["user: my key is [REDACTED]"])


def test_ndcg_expansion_order_and_ideal():
    s, files = mk([("user", "m0 text"), ("user", "m1 text"), ("user", "m2 text")], arm="B")
    units = unit_maps(files, [["user: m0 text\nuser: m1 text\nuser: m2 text"]])[0]
    m = metrics(s, [2], units)
    assert m["nDCG@10"] == pytest.approx(1 / 2.0)  # message 2 is third: 1/log2(4)
    m2 = metrics(s, [0, 2], units)
    assert m2["nDCG@10"] == pytest.approx((1 + 0.5) / (1 + 1 / 1.584962500721156))


def test_strata_boundaries_and_ceiling():
    assert sc.stratum(2000) == "le2k" and sc.stratum(2001) == "2k-4k" and sc.stratum(4000) == "2k-4k" and sc.stratum(4001) == "gt4k"
    assert sc.er_ceiling([3000, 500, 600], 4000) == pytest.approx(2 / 3)
    assert sc.er_ceiling([5000], 4000) == 0.0
