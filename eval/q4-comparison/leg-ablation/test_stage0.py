import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analyze  # noqa: E402
import scorer  # noqa: E402
import stage0  # noqa: E402


def U(rank, uid, s):
    return {"rank": rank, "unit_id": uid, "session_key": s}


class DrawTest(unittest.TestCase):
    MM = {"u1": {"session_key": "sB", "turn": 1}, "u0": {"session_key": "sB", "turn": 0},
          "a2": {"session_key": "sA", "turn": 2}, "a0": {"session_key": "sA", "turn": 0},
          "a1": {"session_key": "sA", "turn": 1}}

    def test_population_is_in_canonical_order(self):
        pop = stage0.population(self.MM)
        self.assertEqual(pop, {"sA": [0, 1, 2], "sB": [0, 1]})
        self.assertEqual(list(pop), ["sA", "sB"])

    def test_draw_follows_the_documented_rng_use(self):
        pop = stage0.population(self.MM)
        rng = np.random.default_rng(42)
        want = {"sA": [0, 1, 2][int(rng.integers(0, 3))], "sB": [0, 1][int(rng.integers(0, 2))]}
        self.assertEqual(stage0.draw_turns(pop, 42), want)
        self.assertEqual(stage0.draw_turns(pop, 42), want)               # a fresh generator every call
        self.assertEqual(stage0.draw_turns(dict(reversed(list(pop.items()))), 42), want)  # input order irrelevant

    def test_seeds_are_42_to_141(self):
        self.assertEqual((stage0.SEEDS.start, stage0.SEEDS.stop - 1, len(stage0.SEEDS)), (42, 141, 100))
        pop = {f"s{i:02d}": list(range(8)) for i in range(30)}
        draws = [tuple(stage0.draw_turns(pop, s).values()) for s in stage0.SEEDS]
        self.assertGreater(len(set(draws)), 50)  # different seeds give different draws

    def test_draw_ranking_restricts_keeps_order_and_appends_absent(self):
        units = [U(1, "a1", "sA"), U(2, "u1", "sB"), U(3, "a0", "sA"), U(4, "u0", "sB")]
        out = stage0.draw_ranking(units, self.MM, {"sA": 0, "sB": 0}, ["sC", "sB", "sA", "sD"])
        self.assertEqual([(u["session_key"], u["unit_id"]) for u in out],
                         [("sA", "a0"), ("sB", "u0"), ("sC", "absent:sC"), ("sD", "absent:sD")])
        self.assertEqual([u["rank"] for u in out], [1, 2, 3, 4])

    def test_drawn_turn_not_returned_leaves_the_session_absent(self):
        units = [U(1, "a0", "sA")]                      # sB's drawn turn (1) was not returned
        out = stage0.draw_ranking(units, self.MM, {"sA": 0, "sB": 1}, ["sA", "sB"])
        self.assertEqual([u["session_key"] for u in out], ["sA", "sB"])
        self.assertEqual(out[1]["unit_id"], "absent:sB")

    def test_unit_outside_the_store_map_is_an_error(self):
        with self.assertRaises(scorer.ScoringError):
            stage0.draw_ranking([U(1, "zz", "sA")], self.MM, {"sA": 0}, ["sA"])
        with self.assertRaises(scorer.ScoringError):
            stage0.draw_ranking([U(1, "a0", "sB")], self.MM, {"sA": 0}, ["sA", "sB"])


class MedianTest(unittest.TestCase):
    def test_even_count_takes_the_lower_middle(self):
        units = [U(2, "x", "sA"), U(5, "y", "sA"), U(7, "z", "sA"), U(9, "w", "sA"), U(1, "p", "sB"), U(3, "q", "sB")]
        out = stage0.median_ranking(units, ["sA", "sB"])
        # sA ranks 2,5,7,9 -> 5 ; sB ranks 1,3 -> 1 (lower middle)
        self.assertEqual([(u["session_key"], u["unit_id"]) for u in out], [("sB", "p"), ("sA", "y")])

    def test_odd_count_and_ties_by_session_key(self):
        units = [U(1, "a", "sZ"), U(2, "b", "sA"), U(3, "c", "sZ"), U(4, "d", "sA"), U(5, "e", "sZ")]
        # sZ: 1,3,5 -> 3 ; sA: 2,4 -> 2 (lower middle). No tie; add a tie:
        out = stage0.median_ranking(units, ["sA", "sZ"])
        self.assertEqual([u["session_key"] for u in out], ["sA", "sZ"])
        tie = [U(1, "a", "sZ"), U(2, "b", "sA"), U(3, "c", "sZ"), U(4, "d", "sA")]
        # sZ ranks 1,3 -> 1 ; sA ranks 2,4 -> 2 : still no tie; real tie via same median rank is impossible
        # across sessions (ranks are unique), so the tie rule only matters for equal values: check key order stable
        out2 = stage0.median_ranking(tie, ["sA", "sZ"])
        self.assertEqual([u["session_key"] for u in out2], ["sZ", "sA"])

    def test_equal_medians_are_broken_by_session_key(self):
        # rank values repeat only in hand-built input; the rule must still order by session key
        units = [U(4, "x", "sZ"), U(4, "y", "sA"), U(4, "z", "sM")]
        out = stage0.median_ranking(units, ["sA", "sM", "sZ"])
        self.assertEqual([u["session_key"] for u in out], ["sA", "sM", "sZ"])

    def test_absent_sessions_appended_in_key_order(self):
        out = stage0.median_ranking([U(1, "a", "s3")], ["s9", "s3", "s1", "s2"])
        self.assertEqual([u["session_key"] for u in out], ["s3", "s1", "s2", "s9"])
        self.assertEqual([u["rank"] for u in out], [1, 2, 3, 4])

    def test_empty_ranking_gives_all_sessions_in_key_order(self):
        out = stage0.median_ranking([], ["b", "a"])
        self.assertEqual([u["session_key"] for u in out], ["a", "b"])


class BChunkTest(unittest.TestCase):
    def test_tie_order_is_session_key_then_chunk_id(self):
        chunks = [(1, "sB", "apple pie recipe"), (2, "sA", "apple pie recipe"), (3, "sA", "apple pie recipe"),
                  (4, "sC", "nothing relevant here")]
        out = stage0.bchunk_ranking(chunks, "apple pie", ["sA", "sB", "sC"])
        self.assertEqual([(u["session_key"], u["unit_id"]) for u in out],
                         [("sA", "c2"), ("sB", "c1"), ("sC", "absent:sC")])

    def test_higher_bm25_match_ranks_first_and_session_by_first_occurrence(self):
        chunks = [(1, "sA", "banana " + "filler " * 40), (2, "sB", "banana banana banana"),
                  (3, "sA", "banana banana banana banana"), (4, "sC", "other")]
        out = stage0.bchunk_ranking(chunks, "banana", ["sA", "sB", "sC"])
        self.assertEqual([u["session_key"] for u in out], ["sA", "sB", "sC"])
        self.assertEqual(out[0]["unit_id"], "c3")   # the session's best chunk is its first occurrence
        self.assertEqual(len({u["session_key"] for u in out}), 3)

    def test_tail_holds_one_entry_per_unmatched_session_in_key_order(self):
        chunks = [(1, "s2", "cat"), (2, "s2", "dog"), (3, "s1", "bird"), (4, "s3", "fish")]
        out = stage0.bchunk_ranking(chunks, "cat", ["s3", "s2", "s1", "s0"])
        self.assertEqual([u["session_key"] for u in out], ["s2", "s0", "s1", "s3"])
        self.assertEqual([u["unit_id"] for u in out][1:], ["absent:s0", "absent:s1", "absent:s3"])

    def test_query_without_token_appends_every_session_in_key_order(self):
        out = stage0.bchunk_ranking([(1, "sB", "x y"), (2, "sA", "z")], "? !", ["sB", "sA", "sC"])
        self.assertEqual([u["session_key"] for u in out], ["sA", "sB", "sC"])

    def test_diacritics_and_or_semantics(self):
        out = stage0.bchunk_ranking([(1, "sA", "café au lait"), (2, "sB", "tea only")], "cafe tea", ["sA", "sB"])
        self.assertEqual({u["unit_id"] for u in out}, {"c1", "c2"})  # both match under OR with remove_diacritics

    def test_scored_list_is_valid_for_the_scorer(self):
        tab = analyze.index_table([{"store_key": "k", "question_id": "q", "base_id": "q", "question_type": "t",
                                    "gold_keys": ["sA"], "sessions": {"sA": "x", "sB": "y"}}])
        out = stage0.bchunk_ranking([(1, "sA", "cat")], "cat", ["sA", "sB"])
        sc = stage0.score_arm_records("B-chunk", [{"store_key": "k", "state": "valid", "units": out}], tab)
        self.assertEqual(sc["k"]["ndcg_session"], 1.0)


class GoldDisplacementTest(unittest.TestCase):
    def test_counts_units_and_sessions_above(self):
        units = [U(1, "1", "d1"), U(2, "2", "d1"), U(3, "3", "g1"), U(4, "4", "d2"), U(5, "5", "g2")]
        out = stage0.gold_displacement(units, {"g1", "g2", "gX"})
        by = {o["gold_session"]: o for o in out}
        self.assertEqual((by["g1"]["session_rank"], by["g1"]["units_above"], by["g1"]["units_above_distractor"]), (2, 2, 2))
        self.assertEqual((by["g2"]["session_rank"], by["g2"]["units_above_gold"], by["g2"]["sessions_above_gold"],
                          by["g2"]["sessions_above_distractor"]), (4, 1, 1, 2))
        self.assertFalse(by["gX"]["present"])


class Step3EndToEnd(unittest.TestCase):
    def test_controls_score_and_contrast_on_a_tiny_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            rows, hist = [], {a: {} for a in analyze.HISTORICAL_ARMS}
            for i in range(3):
                sk = f"sk{i}"
                sess = {f"s{i}{j}": f"x{j}" for j in range(4)}
                rows.append({"store_key": sk, "question_id": f"q{i}", "base_id": f"q{i}", "question_type": "t",
                             "gold_keys": [f"s{i}0"], "sessions": sess})
                mm, units = {}, []
                for j in (3, 2, 1, 0):
                    for t in range(2):
                        uid = f"u{i}{j}{t}"
                        mm[uid] = {"session_key": f"s{i}{j}", "turn": t}
                        units.append({"unit_id": uid, "session_key": f"s{i}{j}", "score": 1.0})
                units = [dict(u, rank=r + 1) for r, u in enumerate(units)]
                d = work / "stores" / "m0" / sk
                d.mkdir(parents=True)
                (d / "memory-map.json").write_text(json.dumps(mm))
                for a in hist:
                    hist[a][sk] = {"store_key": sk, "state": "valid", "units": units}
            table = analyze.index_table(rows)
            keys = scorer.ordered_keys(table)
            res = stage0.step3(work, table, hist, keys)
            self.assertEqual(res["coverage"]["M0"]["turns_persisted_total"], 3 * 8)
            self.assertEqual(res["coverage"]["M0"]["turns_returned_total"], 3 * 8)
            # gold session is last in the ranking; any first-occurrence rule keeps it last
            self.assertAlmostEqual(res["arm_means"]["M0-fo-draw42"]["ndcg_session"], res["arm_means"]["M0-fo-median"]["ndcg_session"])
            names = {c["contrast"] for c in res["contrasts"]}
            self.assertIn("N-3.11.3 - M0-fo-median", names)
            self.assertIn("M0-fo-draw-mean - M0-off-fo-draw-mean", names)
            self.assertEqual(res["draw"]["sensitivity_seeds"], [42, 141])


if __name__ == "__main__":
    unittest.main()
