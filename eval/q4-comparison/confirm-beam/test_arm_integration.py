"""End-to-end check of the smoke pipeline against the real nox-mem 3.11.6 package, offline: fixture
embeddings (8-d, deterministic, no provider), synthetic BEAM-like conversations. Covers the ingest driver
(including a file of more than 20 chunks completed by vectorize()), the origin map against the package's
real chunking, G5, one query embedding replayed to the five arms, trace parity, and the switch fixtures.

Needs BEAM_PKG = path of an installed node_modules/nox-mem 3.11.6 (skipped otherwise; the CI of this repo
does not install it). Example:  BEAM_PKG=/path/node_modules/nox-mem python3 -m pytest -q .
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import beam_core as bc  # noqa: E402
import parse_gold as pg  # noqa: E402
import prepare as pr  # noqa: E402
import run_smoke as rs  # noqa: E402

PKG = os.environ.get("BEAM_PKG")
pytestmark = pytest.mark.skipif(not PKG or not shutil.which("node"), reason="BEAM_PKG (nox-mem 3.11.6) or node not available")


def m(i, role, content, index=None):
    return {"id": i, "role": role, "content": content, "index": index, "question_type": "main_question" if index else None,
            "time_anchor": "March-15-2024" if index else None}


def conversation(cid, salt):
    long_sections = "\n".join(f"## Part {k} {salt}\n" + " ".join(f"tok{salt}{k}w{j}" for j in range(30)) for k in range(26))
    big = " ".join(f"para{salt}{j}" for j in range(650))
    chat = [
        [m(0, "user", f"I want to plan the {salt} garden project with raised beds ->-> 1,1", "1,1"),
         m(1, "assistant", f"Sure.\r\nHere is a plan for {salt}:\n### Step one\nbuy soil 😀\n\n### Step two\nplant seeds"),
         m(2, "user", f"Thanks, what about watering the {salt} beds? ->-> 1,2", "1,1"),
         m(3, "assistant", big)],
        [m(4, "user", f"New topic {salt}: summarize my notes ->-> 2,1", "2,1"),
         m(5, "assistant", long_sections),
         m(6, "user", "ok"),
         m(7, "assistant", "ok")],
    ]
    pq = {"abstention": [{"question": "not answerable?", "rubric": []}],
          "information_extraction": [{"question": f"What soil did I buy for the {salt} garden?", "source_chat_ids": [1]},
                                     {"question": f"How should the {salt} beds be watered?", "source_chat_ids": [2, 2, 3]}],
          "summarization": [{"question": f"Summarize the notes of {salt}", "source_chat_ids": "[5, 4]"}],
          "knowledge_update": [{"question": f"What changed in the {salt} plan?", "source_chat_ids": {"original_info": [0], "updated_info": [4]}}]}
    return {"conversation_id": cid, "chat": chat, "probing_questions": repr(pq)}


def test_smoke_pipeline_offline(tmp_path):
    root = tmp_path / "root"
    rows = {"100K": [conversation("1", "alpha")], "1M": [conversation("2", "omega")]}
    index = {}
    for split, rs_ in rows.items():
        for r in rs_:
            qs, review, _ = pg.parse_conversation(split, r)
            assert not review
            elig = {q["qid"] for q in qs if q["status"] == "eligible"}
            gold = {q["qid"]: q for q in qs}
            index[f"{split}:{r['conversation_id']}"] = pr.prepare_conversation(root, "test-seed", split, r, elig, gold, "smoke")
    (root / "index.json").write_text(json.dumps(index))
    out = tmp_path / "out"
    p = subprocess.run([sys.executable, str(HERE / "run_smoke.py"), "--root", str(root), "--pkg", PKG, "--out", str(out), "--fixture", "--workers", "4"],
                       capture_output=True, text=True, timeout=900)
    rep = json.loads((out / "smoke-report.json").read_text())
    assert p.returncode == 0, (rep.get("result"), json.dumps(rep.get("gates"))[:3000], p.stderr[-2000:])
    g = rep["gates"]
    assert g["ingest"]["pass"] and g["origin_map"]["pass"] and g["embed"]["pass"] and g["search"]["pass"]
    assert g["search"]["states"] == {"valid": 2 * 4 * 5 * 2}
    ing = rep["measure"]["ingest"]
    # the 26-section message makes a C file of more than 20 chunks: the inline cap leaves some chunks without a
    # vector and vectorize() completes them
    over = [v for v in ing.values() if v["inline"]["missing_after_inline"] > 0]
    assert over and all(v["vectorize"]["embedded"] == v["inline"]["missing_after_inline"] for v in over)
    assert "EC@4k" not in json.dumps(rep) and "nDCG" not in json.dumps(rep)


def test_redaction_breaks_the_origin_map(tmp_path):
    """nox-mem's privacy filter rewrites secrets before chunking; the §4 origin map then fails (objection)."""
    root = tmp_path / "root"
    r = conversation("3", "beta")
    fake = "sk-" + "proj-" + "".join(chr(97 + i % 26) for i in range(40))  # built at run time: no secret-shaped literal in git
    r["chat"][0][1]["content"] = "Set it like this:\nOPENAI_API_KEY=" + fake + "\nthen restart"
    qs, _, _ = pg.parse_conversation("100K", r)
    elig = {q["qid"] for q in qs if q["status"] == "eligible"}
    entry = pr.prepare_conversation(root, "seed", "100K", r, elig, {q["qid"]: q for q in qs}, "smoke")
    env = rs.base_env(True, key=True)
    sk = entry["stores"]["C"]
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(root / "stores" / sk), "--fixture"], env)
    assert p.returncode == 0, p.stderr
    rep = json.loads((root / "stores" / sk / "ingest-report.json").read_text())
    assert sum(v["redactions"] for v in rep["per_file"].values()) >= 1
    table = json.loads((root / "scorer" / f"{sk}.json").read_text())
    res = rs.check_map(root, sk, rs._contents(root, entry["stores"]["B"], json.loads((root / "scorer" / f"{entry['stores']['B']}.json").read_text())))
    assert "integrity" in res and table["arm_store"] == "C"


def test_switch_fixtures(tmp_path):
    p = subprocess.run(["node", str(HERE / "switch_fixtures.mjs"), "run", "--pkg", PKG, "--root", str(tmp_path / "sw")], capture_output=True, text=True, timeout=300)
    rep = json.loads(p.stdout)
    assert p.returncode == 0 and rep["pass"], rep
