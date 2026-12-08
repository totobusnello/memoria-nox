import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analyze  # noqa: E402
import fixtures  # noqa: E402
import scorer  # noqa: E402


class AnalyzeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_reproduction_passes_on_a_consistent_tree(self):
        work = fixtures.build_work(self.root)
        res = analyze.reproduce(work)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["target_a"]["pairs"], 4 * 6)
        self.assertTrue(res["target_b"]["restored_report_json"]["ok"])

    def test_reproduction_reports_a_difference_in_the_arms_file(self):
        work = fixtures.build_work(self.root, perturb=True)
        res = analyze.reproduce(work)
        self.assertFalse(res["ok"])
        self.assertIn("M0", res["target_a"]["record_differences"])
        self.assertTrue(any("score" in d for d in res["target_a"]["record_differences"]["M0"]))

    def test_reproduction_catches_one_last_digit_in_report(self):
        work = fixtures.build_work(self.root)
        rep = json.loads((work / "report.json").read_text())
        v = rep["arms"]["M0"]["mean_ndcg_session"]
        rep["arms"]["M0"]["mean_ndcg_session"] = v + 1e-16 if v + 1e-16 != v else v * (1 + 2e-16)
        (work / "report.json").write_text(json.dumps(rep))
        res = analyze.reproduce(work)
        self.assertFalse(res["target_b"]["restored_report_json"]["ok"])
        self.assertTrue(res["target_a"]["ok"])

    def test_main_exit_codes(self):
        work = fixtures.build_work(self.root)
        self.assertEqual(analyze.main(["--work", str(work), "--reproduce", "--out", str(self.root / "o.json")]), 0)
        bad = fixtures.build_work(self.root / "bad", perturb=True)
        self.assertEqual(analyze.main(["--work", str(bad), "--reproduce"]), 1)

    def test_missing_state_is_not_executed(self):
        work = fixtures.build_work(self.root)
        (work / "state" / "M0" / "sk0.json").unlink()
        rec = analyze.attempt_record(work, "M0", "sk0")
        self.assertEqual(rec, {"store_key": "sk0", "state": "not_executed", "units": []})

    def test_remap_follows_the_restored_tree(self):
        p = analyze.remap("/root/lme-s/w-full/attempts/M0/k/att2", Path("/x/restore/w-full"))
        self.assertEqual(p, Path("/x/restore/w-full/attempts/M0/k/att2"))
        with self.assertRaises(scorer.ScoringError):
            analyze.remap("/elsewhere/att", Path("/x"))

    def test_pairing_is_by_store_key_against_the_table(self):
        work = fixtures.build_work(self.root)
        table = analyze.load_table(work)
        a = scorer.score_arm(analyze.validate_arm("M0", analyze.load_arms_file(work, "M0"), table), table)
        b = scorer.score_arm(analyze.validate_arm("B-sess", analyze.load_arms_file(work, "B-sess"), table), table)
        res = analyze.paired_contrast(a, b, table)
        self.assertTrue(res["computed"])
        self.assertEqual(res["n"], 4)
        self.assertIn("paired_sd", res)
        with self.assertRaises(scorer.ScoringError):
            analyze.paired_contrast(a, b, table, keys=["not-a-key"])
        b2 = dict(b)
        b2.pop("sk1")
        with self.assertRaises(scorer.ScoringError):
            analyze.paired_contrast(a, b2, table)
        # record order in the arm file must not matter
        recs = list(reversed(analyze.load_arms_file(work, "M0")))
        a2 = scorer.score_arm(analyze.validate_arm("M0", recs, table), table)
        self.assertEqual(analyze.paired_contrast(a2, b, table), res)

    def test_new_arm_names_validated(self):
        self.assertEqual(analyze.check_arm_name("B-chunk"), "B-chunk")
        self.assertEqual(analyze.check_arm_name("A0"), "A0")
        with self.assertRaises(scorer.ScoringError):
            analyze.check_arm_name("A1")
        work = fixtures.build_work(self.root)
        table = analyze.load_table(work)
        recs = analyze.load_arms_file(work, "M0")
        self.assertEqual(len(analyze.validate_new_arm("B-chunk", recs, table)), 4)
        with self.assertRaises(scorer.ScoringError):
            analyze.validate_new_arm("nope", recs, table)
        # structural validation of the scorer still applies
        bad = json.loads(json.dumps(recs))
        bad[0]["units"][0]["session_key"] = "elsewhere"
        with self.assertRaises(scorer.ScoringError):
            analyze.validate_new_arm("B-chunk", bad, table)

    def test_diff_json_is_exact(self):
        self.assertEqual(analyze.diff_json({"a": [1, 2.0]}, {"a": [1, 2.0]}), [])
        self.assertTrue(analyze.diff_json({"a": 1.0}, {"a": 1}))  # type differs
        self.assertTrue(analyze.diff_json({"a": 0.1 + 0.2}, {"a": 0.3}))


if __name__ == "__main__":
    unittest.main()
