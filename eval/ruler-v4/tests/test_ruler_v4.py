"""Ruler v4 design scripts: fixtures only, no real data, no provider."""
import importlib.util, json, os, re, sqlite3, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, PKG)

import feasibility_counts as fc  # noqa: E402
import plan_sizing as ps  # noqa: E402

SECRET = "segredo-do-dono-nao-pode-sair 4711"


def load_diag_kinds():
    p = os.path.join(ROOT, "audits", "2026-12-13-notes-chunking-diagnostic", "kinds.py")
    spec = importlib.util.spec_from_file_location("diag_kinds", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PATHS = [("memory/mac-docs/a/b.pdf.md", None, None), ("tools/nox-mem/cache/x.txt", None, None),
         ("shared/imports/r/README.md", None, None), ("sessions/s.md", None, None), ("events/e.md", None, None),
         ("memory/2026-01-02.md", None, None), ("agents/nox/memory/2026-01-02-x.md", None, None),
         ("memory/entities/person/p.md", "compiled", None), ("memory/entities/person/p.md", "frontmatter", None),
         ("memory/entities/person/p.md", "timeline", None), ("shared/lessons/l.md", None, None),
         ("x/y.md", None, "lesson"), ("memory/decisions/d.md", None, None), ("memory/project-x.md", None, None),
         ("memory/feedback/f.md", None, None), ("memory/reports/r.md", None, None), ("memory/.dreams/r.md", None, None),
         ("kg/n.md", None, "graph_node"), ("docs/d.md", None, None), ("shared/x.md", None, None),
         ("ROOT.md", None, "shared"), ("weird/place.md", None, None), ("", None, None)]


def fixture_db(path):
    con = sqlite3.connect(path)
    con.executescript("""
      CREATE TABLE chunks(id INTEGER PRIMARY KEY, source_file TEXT, chunk_text TEXT, chunk_type TEXT,
                          section TEXT, source_date TEXT);
      CREATE TABLE vec_chunk_map(vec_rowid INTEGER, chunk_id INTEGER);
      CREATE TABLE search_telemetry(id INTEGER PRIMARY KEY, ts TEXT, query_text TEXT, top_chunk_ids TEXT,
                                    requesting_agent TEXT);
    """)
    body = ("palavra " * 60) + SECRET + (" outra coisa" * 30)
    rows = []
    for i, (sf, sec, ct) in enumerate(PATHS * 4, start=1):
        rows.append((i, sf or "x.md", f"{body} {i}", ct, sec, "2026-01-01" if i % 2 else None))
    con.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?)", rows)
    con.executemany("INSERT INTO vec_chunk_map VALUES (?,?)", [(i, i) for i in range(1, len(rows), 2)])
    con.executemany("INSERT INTO search_telemetry(ts, query_text, top_chunk_ids, requesting_agent) VALUES (?,?,?,?)",
                    [("2026-11-01 10:00:00", SECRET, json.dumps([1, 2, 999999]), "mcp:unknown"),
                     ("2026-11-02 10:00:00", SECRET, json.dumps([3]), "cli:unknown"),
                     ("2026-11-03 10:00:00", SECRET, json.dumps([4]), "probe:semantic-canary")])
    con.commit()
    con.close()


class Kinds(unittest.TestCase):
    def test_kind_rule_is_the_diagnostics(self):
        diag = load_diag_kinds()
        for sf, sec, ct in PATHS:
            self.assertEqual(fc.kind_of(sf, sec, ct), diag.kind_of(sf, sec, ct), sf)

    def test_every_kind_has_a_stratum(self):
        diag = load_diag_kinds()
        for k in diag.KIND_ORDER:
            self.assertIn(fc.stratum_of(k), fc.STRATA)


class PrivacyGuard(unittest.TestCase):
    def test_rejects_free_text(self):
        with self.assertRaises(SystemExit):
            fc.assert_aggregate_only({"strata": {"personal-doc": {"x": SECRET}}})

    def test_rejects_path_as_key(self):
        with self.assertRaises(SystemExit):
            fc.assert_aggregate_only({"memory/mac-docs/a.md": 1})

    def test_accepts_aggregates(self):
        fc.assert_aggregate_only({"strata": {"personal-doc": {"chunks": 3, "share": 0.5, "x": None}},
                                  "frozen_copy_sha256": "a" * 64, "first_ts": "2026-11-01T10:00:00"})


class OnFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "f.db")
        fixture_db(self.db)

    def run_script(self, name):
        r = subprocess.run([sys.executable, "-I", os.path.join(PKG, name), self.db], capture_output=True, text=True,
                           cwd=PKG, env={"PYTHONPATH": PKG})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_feasibility_prints_no_text_and_does_not_touch_the_copy(self):
        before = open(self.db, "rb").read()
        out = self.run_script("feasibility_counts.py")
        self.assertNotIn("segredo", out)
        self.assertNotIn("mac-docs", out)
        d = json.loads(out)
        self.assertEqual(sum(v["chunks"] for v in d["strata"].values()), len(PATHS) * 4)
        self.assertEqual(open(self.db, "rb").read(), before)
        self.assertFalse(os.path.exists(self.db + "-wal"))

    def test_exposure_counts_live_ids_and_never_the_query(self):
        out = self.run_script("exposure_counts.py")
        self.assertNotIn("segredo", out)
        d = json.loads(out)
        self.assertEqual(d["surfaces"]["mcp"]["searches"], 1)
        self.assertEqual(d["surfaces"]["mcp"]["ids_dead"], 1)
        self.assertEqual(d["surfaces"]["cli"]["searches"], 1)

    def test_exposure_source_never_names_query_text(self):
        src = open(os.path.join(PKG, "exposure_counts.py")).read()
        sql = " ".join(re.findall(r'"(SELECT[^"]*)"', src))
        self.assertTrue(sql)
        self.assertNotIn("query_text", sql)
        self.assertNotIn("*", sql)


class Sizing(unittest.TestCase):
    def test_check_value(self):
        self.assertEqual(ps.mcnemar_n(0.20, 0.10, 0.05, 0.80), 155)

    def test_allocation_sums_and_floor(self):
        for kind, total in (("confirm", ps.CONFIRM_N), ("dev", ps.DEV_N)):
            a = ps.allocate(total, ps.FLOOR[kind])
            self.assertEqual(sum(a.values()), total)
            self.assertTrue(all(v >= ps.FLOOR[kind] for v in a.values()))

    def test_confirm_size_powers_the_smallest_front_b_lead(self):
        p_d, d = 10 / 56, 4 / 56
        self.assertLessEqual(ps.mcnemar_n(p_d, d, 0.0125, 0.80), ps.CONFIRM_N)


if __name__ == "__main__":
    unittest.main()
