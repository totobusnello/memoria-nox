"""Tests of the independence audit (PROTOCOL.md §2): match rules, exact candidate generation (checked
against brute force), conversation-pair rule, families and representatives, external consequences."""
import itertools
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import audit as au  # noqa: E402
import beam_core as bc  # noqa: E402

LONG = "the quick brown fox jumps over the lazy dog near the river bank today"


def brute(norms):
    out = set()
    g = [set(au.gram_hashes(n).tolist()) for n in norms]
    for i, j in itertools.combinations(range(len(norms)), 2):
        a, b = g[i], g[j]
        if not a or not b:
            continue
        inter = len(a & b)
        if inter / min(len(a), len(b)) >= 0.8 or inter / len(a | b) >= 0.5:
            out.add((i, j))
    return out


def test_rules_containment_jaccard_short():
    base = LONG
    prefix = " ".join(LONG.split()[:9])  # 9 words: 2 grams, both inside LONG -> containment 1.0
    half = LONG + " " + " ".join(f"extra{i}" for i in range(12))
    unrelated = "completely different words make up this sentence with nothing shared at all here"
    norms = [bc.normalize(x) for x in (base, prefix, half, unrelated)]
    got = au.node_matches(norms, lambda i, j: True)
    assert (0, 1) in got and (1, 2) in got and (0, 2) in got
    assert not any(3 in p for p in got)
    assert len(bc.words(bc.normalize("thanks a lot"))) < 8  # (d): only equality, handled by node identity


def test_candidates_are_exact_against_brute_force():
    rng = random.Random(7)
    vocab = [f"w{i}" for i in range(40)]
    texts = []
    for _ in range(120):
        n = rng.randint(3, 40)
        texts.append(" ".join(rng.choice(vocab) for _ in range(n)))
    # plant near copies
    for i in range(0, 60, 6):
        w = texts[i].split()
        texts.append(" ".join(w[: max(8, int(len(w) * 0.9))]))
    norms = sorted(set(bc.normalize(t) for t in texts))
    assert au.node_matches(norms, lambda i, j: True) == brute(norms)


def _beam(msgs_by_conv, questions=None, gold=None):
    return {ck: {"messages": m, "questions": (questions or {}).get(ck, {}), "gold": (gold or {}).get(ck, {})}
            for ck, m in msgs_by_conv.items()}


def test_families_and_external_consequences():
    shared = [f"{LONG} variant {i} with more tokens to be long enough" for i in range(3)]
    own = lambda tag, n: [" ".join(f"{tag}{i}w{k}" for k in range(10)) for i in range(n)]  # noqa: E731
    beam = _beam({
        "100K:1": shared + own("a", 7),       # 3/10 shared with 500K:2 -> family
        "500K:2": shared + own("b", 12),
        "1M:3": own("c", 10),
        "1M:4": own("d", 9) + ["ok"],          # "ok" equals an external 5-turn session's turn: 1/5 = 20% -> reuse
    }, questions={"1M:3": {"1M:3:information_extraction:0": "What did the user decide about the external thing?",
                           "1M:3:information_extraction:1": "A question nobody else asked at all, really."}},
        gold={"1M:3": {"1M:3:information_extraction:1": [0]}})
    ext = {"questions": [("rc5:locomo", "x1", "what did the user decide about the external thing?")],
           "conversations": {"lme-s:s1": [("ok", False), ("u1", False), ("u2", False), ("u3", False), ("u4", False)],
                             "locomo:c": [(" ".join(f"c0w{k}" for k in range(10)), True)]}}
    res = au.run_audit(beam, ext)
    assert res["families"] == [{"members": ["100K:1", "500K:2"], "representative": "100K:1"}]
    assert res["conversations_removed"] == {"500K:2": "family_non_representative", "1M:3": "external_conversation_reuse",
                                            "1M:4": "external_conversation_reuse"}
    assert res["questions_excluded"] == {"1M:3:information_extraction:0": "external_question_match",
                                         "1M:3:information_extraction:1": "external_evidence_match"}


def test_conversation_rule_uses_the_shorter_one():
    shared = [f"{LONG} variant {i} with more tokens to be long enough" for i in range(2)]
    beam = _beam({"100K:1": shared + [" ".join(f"x{i}w{k}" for k in range(10)) for i in range(18)],
                  "100K:2": shared + [" ".join(f"y{i}w{k}" for k in range(10)) for i in range(3)]})
    res = au.run_audit(beam, {"questions": [], "conversations": {}})
    # 2/5 of the shorter conversation match (40%) although only 2/20 of the longer one do
    assert res["beam_conversation_pairs"][0]["share"] == 0.4
