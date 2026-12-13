#!/usr/bin/env python3
"""Planning numbers for protocol v2.1 (F0 field reading, need census, V-shadow inputs).

Standard library only, no data read: every input is a constant below, with its source in
PROTOCOL.md. Prints JSON; `--json PATH` also writes it.

    python3 eval/memory-utility/f0_planning.py --json eval/memory-utility/f0-planning-2026-12-13.json
"""
from __future__ import annotations

import argparse
import json
import math

Z = 1.959963984540054  # two-sided 95%

# Inputs (sources in PROTOCOL.md).
CENSUS_N = 60                      # owner's census size (v1 O12, kept in v2)
INCLUSION_THRESHOLD = 3650722201  # floor(0.85 * 2**32): first 4 bytes of the HMAC, big-endian, below it
INCLUSION_P = INCLUSION_THRESHOLD / 2**32  # effective inclusion probability (v2 used one byte: 218/256)
OWNER_SESSIONS_ABSENT_PERIOD = 88  # drafting count, 2026-11-17 14:24 -> 2026-12-13 14:34 UTC (PROTOCOL §9);
                                   # >= 3 assistant messages, no sidechain: a lower bound for v2.1's
                                   # prospective owner stratum, which drops both cuts
ABSENT_PERIOD_DAYS = 26 + 10 / 1440  # 2026-11-17 14:24 -> 2026-12-13 14:34 UTC (Grok v2: was 26.6 from 00:00)
WINDOW_DAYS = 21                   # F0 window, PROTOCOL §3
PREVALENCES = (0.05, 0.10, 0.20, 0.30)


def wilson(x: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def _binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


def clopper_pearson(x: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact 95% interval by bisection on the binomial tails (both monotone in p)."""
    lower = 0.0
    if x > 0:  # P(X >= x | p) rises with p: find where it equals alpha/2
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if 1 - _binom_cdf(x - 1, n, mid) < alpha / 2:
                lo = mid
            else:
                hi = mid
        lower = (lo + hi) / 2
    upper = 1.0
    if x < n:  # P(X <= x | p) falls with p: find where it equals alpha/2
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if _binom_cdf(x, n, mid) > alpha / 2:
                lo = mid
            else:
                hi = mid
        upper = (lo + hi) / 2
    return (lower, upper)


def r(v: float, d: int = 3) -> float:
    return round(v, d)


def one_sided(x: int, n: int) -> tuple[float, float]:
    """One-sided 95% exact bounds (each side of the two-sided 90% Clopper-Pearson interval)."""
    return clopper_pearson(x, n, alpha=0.10)


def regions(n: int, line: float) -> dict:
    """Counts out of n whose one-sided 95% bound falls wholly on one side of `line` (PROTOCOL §10)."""
    below = [x for x in range(n + 1) if one_sided(x, n)[1] < line]
    above = [x for x in range(n + 1) if one_sided(x, n)[0] >= line]
    return {"below_if_x_at_most": max(below) if below else None,
            "above_if_x_at_least": min(above) if above else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args()

    rate = OWNER_SESSIONS_ABSENT_PERIOD / ABSENT_PERIOD_DAYS
    expected_eligible = rate * WINDOW_DAYS
    out: dict = {
        "census": {
            "n": CENSUS_N,
            "prevalence_halfwidth_normal_p50": r(Z * math.sqrt(0.25 / CENSUS_N)),
            "prevalence_wilson_examples": {
                f"{x}/{CENSUS_N}": [r(a) for a in wilson(x, CENSUS_N)] for x in (3, 6, 12, 18, 30)
            },
            "expected_needed_sessions": {str(p): r(p * CENSUS_N, 1) for p in PREVALENCES},
            "coverage_clopper_pearson_examples": {
                f"{k}/{m}": [r(a) for a in clopper_pearson(k, m)]
                for k, m in ((0, 3), (1, 3), (3, 6), (6, 12), (9, 18))
            },
        },
        "sampling": {
            "owner_sessions_per_day_absent_period": r(rate, 2),
            "expected_eligible_owner_sessions_in_window": r(expected_eligible, 1),
            "inclusion_threshold_uint32": INCLUSION_THRESHOLD,
            "inclusion_p_effective": r(INCLUSION_P, 9),
            "expected_census_size": r(INCLUSION_P * expected_eligible, 1),
        },
        "rule_2026_11_08": {
            "search_share_wilson_examples": {
                f"{x}/{n}": [r(a) for a in wilson(x, n)] for x, n in ((4, 20), (8, 40), (2, 40), (0, 40), (12, 60))
            },
        },
        "decision_regions_one_sided_95": {
            "need_at_first_index_decision_line_0.10": {str(n): regions(n, 0.10) for n in (40, 50, 60, 70)},
            "timely_among_needed_line_0.333": {str(m): regions(m, 1 / 3) for m in (3, 6, 9, 12, 18, 24)},
            "adoption_p_any_line_0.20": {str(n): regions(n, 0.20) for n in (20, 40, 70)},
            "excess_p_any_line_0.80": {str(n): regions(n, 0.80) for n in (20, 40, 70)},
        },
        "v_inputs": {
            "one_sided_95_upper_bound_0_of_7": r(1 - 0.05 ** (1 / 7)),
        },
        "u_inputs": {
            "net_effect_example_5pct_M_plus15_minus2": r(0.05 * 0.15 - 0.95 * 0.02, 4),
            "break_even_M_share_plus15_minus2": r(0.02 / (0.15 + 0.02), 4),
        },
    }
    text = json.dumps(out, indent=2, sort_keys=True)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
