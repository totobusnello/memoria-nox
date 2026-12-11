"""Test of the smoke-based projection (project.from_smoke) on a synthetic report."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import project as pj  # noqa: E402


def test_from_smoke_scales_by_arm(tmp_path):
    for sk in ("bs", "cs"):
        d = tmp_path / "stores" / sk
        d.mkdir(parents=True)
        (d / "snapshot.db").write_bytes(b"x" * 1000)
    index = {"100K:1": {"part": "smoke", "stores": {"B": "bs", "C": "cs"}}, "100K:2": {"part": "primary", "stores": {"B": "bp", "C": "cp"}}}
    payload = {"bs": {"chunks": 10, "tokens_ceil": 1000}, "cs": {"chunks": 20, "tokens_ceil": 1000},
               "bp": {"chunks": 100, "tokens_ceil": 10000}, "cp": {"chunks": 200, "tokens_ceil": 10000}}
    m = lambda calls, nusd: {"calls": calls, "calls_ok": calls, "calls_429": 0, "calls_5xx": 0, "calls_error": 0, "retries": 0,  # noqa: E731
                             "text_chars": 4000, "reserved_nusd": nusd}
    rep = {"measure": {"ingest": {"bs": {"chunks": 10, "wall_s": 5.0, "measure": m(3, pj.reserve_nusd(1000) // 2)},
                                  "cs": {"chunks": 20, "wall_s": 10.0, "measure": m(20, pj.reserve_nusd(1000))}},
                       "embed": {"100K:1": {"calls": 2, "reserved_nusd": 2000, "text_chars": 80}},
                       "search": {"wall_s": 100.0, "workers": 2, "search_ms_median": 900, "search_ms_p95": 1500, "attempts_over_one": 0},
                       "ledger_total": {"committed_nusd": 10**9}},
           "gates": {"search": {"searches": 20}}}
    out = pj.from_smoke(rep, payload, index, tmp_path, {"smoke": 2, "primary": 20}, ingest_workers=1)
    b, c = out["per_arm"]["B"], out["per_arm"]["C"]
    assert b["remaining"]["reserve_usd_scaled"] == round(pj.reserve_nusd(10000) * 0.5 / pj.NANO, 4)
    assert c["remaining"]["reserve_usd_scaled"] == round(pj.reserve_nusd(10000) / pj.NANO, 4)
    assert b["remaining"]["process_h"] == round(100 / 2 / 3600, 2) and c["remaining"]["calls"] == 200
    assert b["remaining"]["store_bytes"] == 10000 and out["query"]["remaining"]["reserve_usd"] == round(20000 / pj.NANO, 6)
    assert out["search"]["remaining"]["searches"] == 200 and out["money"]["smoke_ledger_usd"] == 1.0
