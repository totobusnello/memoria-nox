"""run_full.py (ledger carry and cap, primary manifest check, resume bookkeeping, process stop) and score_full.py
(completeness refusal, zero scoring of technical failures, analysis). No package needed; the cap refusal runs
../lme-s/ledger.mjs with node when node is available."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import run_full as rf  # noqa: E402
import score_full as sf  # noqa: E402


def smoke_ledger(d: Path, committed: int, cap: int = rf.CAP_NUSD) -> Path:
    d.mkdir(parents=True)
    lines = [{"op": "reserve", "nusd": committed - 100, "id": 1}, {"op": "reserve", "nusd": 100, "id": 2}]
    (d / "ledger.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines))
    (d / "total.json").write_text(json.dumps({"cap_nusd": cap, "committed_nusd": committed, "reservations": 2}) + "\n")
    return d


def test_ledger_carry_counts_the_smoke_and_leaves_it_untouched(tmp_path):
    sm = smoke_ledger(tmp_path / "smoke", rf.SMOKE_NUSD)
    before = (sm / "ledger.jsonl").read_bytes(), (sm / "total.json").read_bytes()
    tot = rf.init_ledger(tmp_path / "full", sm)
    assert tot == {"cap_nusd": 35_000_000_000, "committed_nusd": 1_505_114_820, "reservations": 0}
    first = json.loads((tmp_path / "full" / "ledger.jsonl").read_text().splitlines()[0])
    assert first["op"] == "carry" and first["nusd"] == rf.SMOKE_NUSD and first["reservations"] == 2
    assert ((sm / "ledger.jsonl").read_bytes(), (sm / "total.json").read_bytes()) == before
    # reopening checks it; a second init with the same carry is a no-op
    assert rf.init_ledger(tmp_path / "full", None)["committed_nusd"] == rf.SMOKE_NUSD


def test_ledger_carry_refusals(tmp_path):
    with pytest.raises(rf.Stop, match="differs from the smoke"):
        rf.init_ledger(tmp_path / "a", smoke_ledger(tmp_path / "s1", rf.SMOKE_NUSD + 1))
    with pytest.raises(rf.Stop, match="not US"):
        rf.init_ledger(tmp_path / "b", smoke_ledger(tmp_path / "s2", rf.SMOKE_NUSD, cap=40_000_000_000))
    with pytest.raises(rf.Stop, match="needs --carry-ledger"):
        rf.init_ledger(tmp_path / "c", None)
    s3 = smoke_ledger(tmp_path / "s3", rf.SMOKE_NUSD)
    (s3 / "ledger.jsonl").write_text(json.dumps({"op": "reserve", "nusd": 5}) + "\n")
    with pytest.raises(rf.Stop, match="does not add up"):
        rf.init_ledger(tmp_path / "d", s3)
    # an existing ledger without the carry line, or with another cap, is refused
    rf.init_ledger(tmp_path / "e", smoke_ledger(tmp_path / "s4", rf.SMOKE_NUSD))
    t = json.loads((tmp_path / "e" / "total.json").read_text())
    t["cap_nusd"] = 1
    (tmp_path / "e" / "total.json").write_text(json.dumps(t))
    with pytest.raises(rf.Stop, match="cap"):
        rf.init_ledger(tmp_path / "e", None)


@pytest.mark.skipif(not shutil.which("node"), reason="node not available")
def test_the_next_call_is_refused_before_the_cap_is_crossed(tmp_path):
    """Carry close to the cap: a reservation that would cross US$ 35 is refused (exit 2 in the arm), one that
    fits is accepted; the total never exceeds the cap."""
    near = rf.CAP_NUSD - 1000
    rf.init_ledger(tmp_path / "full", smoke_ledger(tmp_path / "smoke", near), expect_carry_nusd=near)
    js = (
        "const {openLedger, LedgerRefusal} = await import(process.argv[1]);"
        "const l = openLedger(process.argv[2], {arm: 't'});"
        "const out = [];"
        "for (const n of [4, 400, 4]) { try { l.reserve('embed', JSON.stringify({content: {parts: [{text: 'x'.repeat(n)}]}})); out.push('ok'); }"
        " catch (e) { out.push(e instanceof LedgerRefusal ? 'refused' : 'error'); } }"
        "console.log(JSON.stringify(out));"
    )
    p = subprocess.run(["node", "--input-type=module", "-e", js, str(HERE.parent / "lme-s" / "ledger.mjs"), str(tmp_path / "full")],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == ["ok", "refused", "ok"]  # 1 token = 180 nusd fits; 100 tokens = 18,000 would cross
    tot = json.loads((tmp_path / "full" / "total.json").read_text())
    assert tot["committed_nusd"] == near + 2 * 180 <= rf.CAP_NUSD and tot["reservations"] == 2


def _root(tmp_path, convs: dict[str, list[str]], part="primary"):
    """Minimal ROOT: index, scorer tables (B and C) and query files."""
    root = tmp_path / "root"
    (root / "scorer").mkdir(parents=True)
    (root / "queries").mkdir()
    index = {}
    for ck, qids in convs.items():
        qs = [{"qkey": f"k-{q}", "qid": q, "split": ck.split(":")[0], "type": "t", "gold_pos": [0]} for q in qids]
        stores = {}
        for arm in ("B", "C"):
            sk = f"{arm}-{ck.replace(':', '_')}"
            (root / "scorer" / f"{sk}.json").write_text(json.dumps({"questions": qs}))
            stores[arm] = sk
        qf = f"q-{ck.replace(':', '_')}.json"
        (root / "queries" / qf).write_text(json.dumps([{"qkey": q["qkey"], "query": "?"} for q in qs]))
        index[ck] = {"part": part, "split": ck.split(":")[0], "stores": stores, "queries": qf, "questions": len(qs)}
    return root, index


def _manifest(convs: dict[str, list[str]], extra_rows=()):
    rows = [{"conversation": ck, "qid": q, "part": "primary", "status": "eligible"} for ck, qs in convs.items() for q in qs]
    return {"rows": rows + list(extra_rows)}


def test_check_manifest(tmp_path):
    convs = {"100K:1": ["100K:1:a:0", "100K:1:a:1"], "1M:3": ["1M:3:b:0"]}
    root, index = _root(tmp_path, convs)
    excl = [{"conversation": "1M:3", "qid": "1M:3:b:1", "part": "primary", "status": "empty_gold"},
            {"conversation": "500K:9", "qid": "500K:9:x:0", "part": "smoke", "status": "eligible"}]
    ok = rf.check_manifest(index, _manifest(convs, excl), root, fixture=True)
    assert ok["pass"] and ok["questions"] == 3
    # outside --fixture the counts of the frozen primary manifest are required
    assert not rf.check_manifest(index, _manifest(convs), root, fixture=False)["pass"]
    # a missing eligible question, an extra conversation, a smoke conversation in the root
    bad = rf.check_manifest(index, _manifest({**convs, "100K:1": ["100K:1:a:0", "100K:1:a:1", "100K:1:a:2"]}), root, True)
    assert not bad["pass"] and "missing 1" in bad["fails"][0]
    assert not rf.check_manifest(index, _manifest({"100K:1": convs["100K:1"]}), root, True)["pass"]
    index["1M:3"]["part"] = "smoke"
    assert not rf.check_manifest(index, _manifest(convs), root, True)["pass"]


def test_pending_jobs_and_state_counts(tmp_path):
    convs = {"100K:1": ["100K:1:a:0", "100K:1:a:1"]}
    root, index = _root(tmp_path, convs)
    jobs = rf.search_jobs(root, index, tmp_path / "out")
    assert len(jobs) == 2 * 5 * 2
    done = {rf.job_key("k-100K:1:a:0", arm, t) for arm in rf.ARMS for t in (True, False)}
    assert len(rf.pending_jobs(jobs, done)) == 10
    states = {k: {"state": "valid"} for k in done}
    states[rf.job_key("k-100K:1:a:1", "B", True)] = {"state": "technical_failure"}
    c = rf.state_counts(index, root, states)
    assert c["primary_pairs"] == {"executed": 1, "not_executed": 1}
    assert c["scored"]["B"] == {"valid": 1, "technical_failure": 1} and c["scored"]["C-k10"] == {"valid": 1, "not_executed": 1}


def test_journal_lines_cut_by_a_kill_are_ignored(tmp_path):
    p = tmp_path / "s.jsonl"
    j = rf.Journal(p)
    j.append({"a": 1})
    with p.open("a") as f:
        f.write('{"a": 2, "b"')
    assert rf.read_jsonl(p) == [{"a": 1}]


def test_procs_kill_all_stops_running_children():
    procs = rf.Procs()
    import threading
    res = {}

    def go():
        t0 = time.monotonic()
        res["p"] = procs.run(["sleep", "30"], env=dict(os.environ))
        res["s"] = time.monotonic() - t0
    th = threading.Thread(target=go)
    th.start()
    time.sleep(0.5)
    procs.kill_all()
    th.join(10)
    assert res["s"] < 10 and res["p"].returncode != 0
    with pytest.raises(rf.Stop):
        procs.run(["true"])


# ------------------------------------------------------------------------------------------------------
# score_full


def _states(qkeys, arms=sf.ARMS, state="valid", vec="v"):
    return {(q, arm, True): {"state": state, "vector_sha256": vec} for q in qkeys for arm in arms}


def test_completeness_refusals():
    qs = [{"qkey": "q1"}, {"qkey": "q2"}]
    full = _states(["q1", "q2"])
    assert sf.check_complete(qs, full)["primary_not_executed"] == 0
    # exploratory arm missing: allowed (counted); a technical failure is executed
    s = dict(full)
    del s[("q1", "C-dense", True)]
    s[("q2", "B", True)] = {"state": "technical_failure"}
    c = sf.check_complete(qs, s)
    assert c["counts"]["C-dense"] == {"valid": 1, "not_executed": 1} and c["counts"]["B"]["technical_failure"] == 1
    # a primary search not executed: refused
    s = dict(full)
    del s[("q2", "C-k10", True)]
    with pytest.raises(sf.Refused, match="not executed"):
        sf.check_complete(qs, s)
    # an integrity violation anywhere: refused
    s = dict(full)
    s[("q1", "B-k10id", False)] = {"state": "integrity"}
    with pytest.raises(sf.Refused, match="integrity"):
        sf.check_complete(qs, s)
    # two vectors for one question: refused
    s = dict(full)
    s[("q1", "C-default", True)] = {"state": "valid", "vector_sha256": "w"}
    with pytest.raises(sf.Refused, match="one query vector"):
        sf.check_complete(qs, s)


def test_load_states_refuses_two_final_lines(tmp_path):
    (tmp_path / "search-states.jsonl").write_text(json.dumps({"qkey": "q", "arm": "B", "trace": True, "state": "valid"}) + "\n" +
                                                 json.dumps({"qkey": "q", "arm": "B", "trace": False, "state": "valid"}) + "\n")
    assert len(sf.load_states(tmp_path)) == 2
    with (tmp_path / "search-states.jsonl").open("a") as f:
        f.write(json.dumps({"qkey": "q", "arm": "B", "trace": True, "state": "valid"}) + "\n")
    with pytest.raises(sf.Refused):
        sf.load_states(tmp_path)


def test_technical_failure_scores_zero():
    z = sf.zero_metrics([0, 1], {0: 10, 1: 5000})
    assert z["EC@4k"] == z["ER@4k"] == z["Hit@4k"] == z["nDCG@10"] == 0.0
    assert z["EC@4k_by_stratum"] == {"gt4k": 0.0, "le2k": 0.0}
    assert z["ER@4k_ceiling"] == 0.5


def _rows(diff_by_conv: dict[str, float], per=6, states=None):
    rows = []
    for ck, dd in diff_by_conv.items():
        for i in range(per):
            base = 0.3 + 0.01 * i
            m = {arm: {"EC@4k": base, "ER@4k": 0.0, "EC@2k": base, "EC@8k": base, "Hit@4k": 1.0, "nDCG@10": 0.5,
                       "EC@4k_by_stratum": {"le2k": base}, "ER@4k_ceiling": 1.0} for arm in sf.ARMS}
            m["C-k10"] = {**m["C-k10"], "EC@4k": base + dd, "EC@4k_by_stratum": {"le2k": base + dd}}
            rows.append({"qkey": f"{ck}-{i}", "conversation": ck, "split": ck.split(":")[0], "type": "t" if i % 2 else "u",
                         "gold_lengths": [100], "states": {arm: "valid" for arm in sf.ARMS}, "metrics": m})
    return rows


def test_analyse_decision_rule_and_structure():
    convs = {f"{s}:{i}": d for s in ("100K", "500K", "1M") for i, d in enumerate((0.08, 0.10, 0.12, 0.09))}
    res = sf.analyse(_rows(convs))
    p = res["primary"]
    assert p["decision"] == {"call": "C-k10 better", "practically_important": True}
    assert p["cluster_bootstrap_stratified"]["n_clusters"] == 12 and abs(p["cluster_bootstrap_stratified"]["estimate"] - 0.0975) < 1e-9
    assert set(p["sensitivity"]) == {"wild_cluster_bootstrap", "question_bootstrap", "complete_pairs"}
    assert set(res["exploratory"]) >= {"C-dense - B", "C-dense - C-k10", "C-default - B", "B-k10id - C-k10"}
    assert not any("decision" in v or "call" in v for v in res["exploratory"].values() if isinstance(v, dict))
    assert res["by_split"]["1M"]["n_questions"] == 24 and set(res["by_type"]) == {"t", "u"}
    assert abs(res["by_gold_length_stratum"]["le2k"]["C-k10 - B"] - 0.0975) < 1e-9
    # mixed signs straddling zero: no difference shown, never equivalence
    mixed = {f"{s}:{i}": d for s in ("100K", "500K", "1M") for i, d in enumerate((0.05, -0.05, 0.02, -0.03))}
    assert sf.analyse(_rows(mixed))["primary"]["decision"]["call"] == "no difference shown"
    # positive but the lower bound below 0.03: better, not practically important
    small = {f"{s}:{i}": d for s in ("100K", "500K", "1M") for i, d in enumerate((0.010, 0.012, 0.011, 0.013))}
    assert sf.analyse(_rows(small))["primary"]["decision"] == {"call": "C-k10 better", "practically_important": False}


def test_complete_pairs_sensitivity_drops_technical_failures():
    convs = {f"{s}:{i}": 0.1 for s in ("100K", "500K", "1M") for i in range(3)}
    rows = _rows(convs)
    for r in rows[:6]:
        r["states"]["B"] = "technical_failure"
        r["metrics"]["B"] = {k: (0.0 if not isinstance(v, dict) else {kk: 0.0 for kk in v}) for k, v in r["metrics"]["B"].items()}
    res = sf.analyse(rows)
    assert res["primary"]["sensitivity"]["complete_pairs"]["n_questions"] == len(rows) - 6
    assert res["primary"]["cluster_bootstrap_stratified"]["n_questions"] == len(rows)
