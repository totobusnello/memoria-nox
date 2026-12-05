"""Tests of the spending cap (PROTOCOL.md §4 G9): ledger.py and ledger.mjs share one directory format.
Stdlib + node only."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ledger as L  # noqa: E402

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="node not found")

PY_WORKER = """
import sys; sys.path.insert(0, %r)
import ledger as L
from pathlib import Path
led = L.Ledger(Path(sys.argv[1]), {"arm": "py"})
for _ in range(int(sys.argv[2])):
    led.reserve(int(sys.argv[3]), "embed")
"""
JS_WORKER = """
import { openLedger } from %r;
const led = openLedger(process.argv[2], { arm: "js" });
for (let i = 0; i < Number(process.argv[3]); i++) led.reserve("embed", "x".repeat(Number(process.argv[4])));
"""


def lines(d):
    return [json.loads(x) for x in (d / "ledger.jsonl").read_text().splitlines()]


def test_reserve_reconcile_and_refusal(tmp_path):
    L.init(tmp_path, 0.001)  # 1,000,000 nano-USD
    led = L.Ledger(tmp_path)
    r1 = led.reserve(400_000, "generate")
    led.reconcile(r1, 400_000, 100_000)
    assert L.read_total(tmp_path)["committed_nusd"] == 100_000
    led.reserve(900_000, "embed")
    with pytest.raises(L.CapExceeded):
        led.reserve(1, "embed")
    tot = L.read_total(tmp_path)
    assert tot["committed_nusd"] == 1_000_000 and tot["reservations"] == 2
    assert [x["op"] for x in lines(tmp_path)] == ["reserve", "reconcile", "reserve"]
    assert not (tmp_path / "lock").exists()


def test_uninitialised_ledger_is_refused(tmp_path):
    with pytest.raises(L.LedgerError):
        L.Ledger(tmp_path)


def test_reservation_arithmetic():
    assert L.embed_reservation(4000) == 1000 * 150 * 1.2  # 4 chars per token, US$ 0.15 / M, x 1.2
    assert L.embed_reservation(4001) == round(1001 * 150 * 1.2)
    assert L.generate_reservation(400, 100) == round((100 * 100 + 100 * 400) * 1.2)
    assert L.generate_reservation(400, None) == round((100 * 100 + 65536 * 400) * 1.2)
    assert L.generate_actual({"promptTokenCount": 10, "candidatesTokenCount": 3, "thoughtsTokenCount": 2}) == 10 * 100 + 5 * 400


def test_guard_embed_exits_2_over_the_cap(tmp_path):
    L.init(tmp_path, 0.0)
    code = f"import sys; sys.path.insert(0, {str(HERE)!r}); import ledger as L; from pathlib import Path; L.guard_embed(L.Ledger(Path({str(tmp_path)!r})), 10, 'embed'); print('sent')"
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert p.returncode == 2 and "G9" in p.stderr and "sent" not in p.stdout


@needs_node
def test_concurrent_python_and_node_processes_share_one_exact_total(tmp_path):
    L.init(tmp_path, 1000.0)
    js = tmp_path.parent / f"{tmp_path.name}-w.mjs"
    js.write_text(JS_WORKER % str(HERE / "ledger.mjs"))
    procs = [subprocess.Popen([sys.executable, "-c", PY_WORKER % str(HERE), str(tmp_path), "40", "180"]) for _ in range(4)]
    procs += [subprocess.Popen([NODE, str(js), str(tmp_path), "40", "4000"]) for _ in range(4)]
    assert all(p.wait(timeout=120) == 0 for p in procs)
    tot = L.read_total(tmp_path)
    js_each = L.embed_reservation(4000)
    assert tot["reservations"] == 320
    assert tot["committed_nusd"] == 160 * 180 + 160 * js_each
    rows = lines(tmp_path)
    assert sorted(r["id"] for r in rows) == list(range(1, 321))
    assert sum(r["nusd"] for r in rows) == tot["committed_nusd"]


@needs_node
def test_node_refusal_and_generate_reconciliation(tmp_path):
    L.init(tmp_path, 0.01)
    js = tmp_path.parent / f"{tmp_path.name}-g.mjs"
    js.write_text(f"""
import {{ openLedger, LedgerRefusal }} from {str(HERE / 'ledger.mjs')!r};
const led = openLedger(process.argv[2]);
const r = led.reserve("generate", JSON.stringify({{ generationConfig: {{ maxOutputTokens: 100 }} }}));
const actual = led.reconcile(r, {{ promptTokenCount: 10, candidatesTokenCount: 5 }});
let refused = false;
try {{ led.reserve("embed", "x".repeat(400000000 / 4)); }} catch (e) {{ refused = e instanceof LedgerRefusal; }}
console.log(JSON.stringify({{ r, actual, refused }}));
""")
    out = json.loads(subprocess.run([NODE, str(js), str(tmp_path)], capture_output=True, text=True, check=True).stdout)
    assert out["r"]["nusd"] == L.generate_reservation(0, 100)  # no "text" in the body: output only
    assert out["actual"] == 10 * 100 + 5 * 400 and out["refused"] is True
    assert L.read_total(tmp_path)["committed_nusd"] == out["actual"]


@needs_node
def test_node_counts_the_text_sent_not_the_json_around_it(tmp_path):
    js = tmp_path / "t.mjs"
    js.write_text(f"""
import {{ textChars }} from {str(HERE / 'ledger.mjs')!r};
const one = JSON.stringify({{ model: "m", content: {{ parts: [{{ text: "abcd" }}] }}, taskType: "RETRIEVAL_DOCUMENT" }});
const batch = JSON.stringify({{ requests: [{{ content: {{ parts: [{{ text: "ab" }}] }} }}, {{ content: {{ parts: [{{ text: "xyz" }}] }} }}] }});
console.log(JSON.stringify([textChars(one), textChars(batch), textChars("not json")]));
""")
    out = json.loads(subprocess.run([NODE, str(js)], capture_output=True, text=True, check=True).stdout)
    assert out == [4, 5, 8]
