#!/usr/bin/env python3
"""Ruler v4 sizing, deterministic (no data, no provider): writes the planning JSON that PROTOCOL.md §6 cites.

CI re-runs it and diffs the committed JSON, so a number in the protocol cannot drift from its formula.

1. Paired binary outcome (evidence delivered, yes/no per query, two arms on the same query): McNemar sample size
   (Connor 1987), n = (z_a * sqrt(p_d) + z_b * sqrt(p_d - d^2))^2 / d^2, with p_d the share of discordant pairs and d
   the difference in proportions. Check value: p_d 0.20, d 0.10, two-sided 0.05, power 0.80 gives 155 (Codex, 2026-12-13,
   quoted "about 157").
2. Minimum detectable difference at the planned confirmation size, and the non-inferiority margin that size can
   reach (a power gate that cannot reach its own margin is decoration: memory `a power gate cannot see whether
   equivalence is reachable`).
3. Allocation of the confirmation and development sets over the six strata: proportional to the square root of the
   corpus share (a compromise between corpus weight and per-stratum precision), with a floor.
4. Owner time and provider spend ceilings, as planned (the inputs are named; the spend uses list prices that are
   ASSUMED, not checked, and the protocol's stop rule binds instead).
"""
import json, math, sys
from statistics import NormalDist

Z = NormalDist().inv_cdf

# Corpus shares per stratum on the frozen copy of 2026-12-13 (feasibility-counts.json, `share_of_chunks`).
SHARES = {"personal-doc": 0.4103, "ocr-cache": 0.1632, "notes-entities": 0.1168, "session": 0.1407,
          "import": 0.1414, "other": 0.0276}
CONFIRM_N = 420
DEV_N = 180
FLOOR = {"confirm": 30, "dev": 15}
ATTRITION = 0.30            # share of generated items the validity filter is planned to drop (stage 0 measures it)


def mcnemar_n(p_d, d, alpha, power, sided=2):
    za = Z(1 - alpha / sided)
    zb = Z(power)
    if d * d >= p_d:
        return None
    return math.ceil((za * math.sqrt(p_d) + zb * math.sqrt(p_d - d * d)) ** 2 / (d * d))


def mdd(n, p_d, alpha, power, sided=2):
    """Smallest d with mcnemar_n(p_d, d) <= n (bisection)."""
    lo, hi = 1e-4, math.sqrt(p_d) - 1e-6
    for _ in range(80):
        mid = (lo + hi) / 2
        m = mcnemar_n(p_d, mid, alpha, power, sided)
        if m is not None and m <= n:
            hi = mid
        else:
            lo = mid
    return round(hi, 4)


def ni_margin(n, p_d, alpha, power):
    """Non-inferiority margin reachable at n when the true difference is 0 (one-sided alpha)."""
    return round((Z(1 - alpha) + Z(power)) * math.sqrt(p_d / n), 4)


def allocate(total, floor):
    w = {s: math.sqrt(v) for s, v in SHARES.items()}
    alloc = {s: floor for s in SHARES}
    rest = total - floor * len(SHARES)
    tw = sum(w.values())
    raw = {s: rest * w[s] / tw for s in SHARES}
    for s in SHARES:
        alloc[s] += int(raw[s])
    left = total - sum(alloc.values())
    for s in sorted(SHARES, key=lambda s: raw[s] - int(raw[s]), reverse=True)[:left]:
        alloc[s] += 1
    return alloc


def main():
    out = {"inputs": {"shares": SHARES, "confirm_n": CONFIRM_N, "dev_n": DEV_N, "floor": FLOOR,
                      "attrition_planned": ATTRITION}}
    out["check_codex_p20_d10"] = mcnemar_n(0.20, 0.10, 0.05, 0.80)
    grid = {}
    for p_d in (0.10, 0.20, 0.30):
        for d in (0.03, 0.05, 0.07, 0.10, 0.15, 0.25):
            grid[f"pd{int(p_d*100):02d}_d{int(round(d*100)):02d}"] = mcnemar_n(p_d, d, 0.05, 0.80)
    out["mcnemar_n_two_sided_05_power_80"] = grid
    # Holm over four primary tests: the first is tested at 0.05/4.
    out["mdd_at_confirm"] = {f"pd{int(p*100):02d}": {"alpha_05": mdd(CONFIRM_N, p, 0.05, 0.80),
                                                      "alpha_0125_holm_first": mdd(CONFIRM_N, p, 0.0125, 0.80)}
                             for p in (0.10, 0.20, 0.30)}
    out["ni_margin_at_confirm_one_sided_025"] = {f"pd{int(p*100):02d}": ni_margin(CONFIRM_N, p, 0.025, 0.80)
                                                  for p in (0.10, 0.15, 0.20)}
    # What Front B's v3 readings imply (56 strict queries, 2026-12-13 audit): discordance and difference.
    out["front_b_v3_readings"] = {
        "limit_5_to_10": {"gained": 16, "lost": 1, "n": 56, "p_d": round(17 / 56, 4), "d": round(15 / 56, 4),
                          "n_needed": mcnemar_n(17 / 56, 15 / 56, 0.0125, 0.80)},
        "salience_shadow_at_limit_5": {"gained": 7, "lost": 3, "n": 56, "p_d": round(10 / 56, 4),
                                       "d": round(4 / 56, 4), "n_needed": mcnemar_n(10 / 56, 4 / 56, 0.0125, 0.80)},
    }
    out["allocation"] = {"confirm": allocate(CONFIRM_N, FLOOR["confirm"]), "dev": allocate(DEV_N, FLOOR["dev"])}
    gen = math.ceil((CONFIRM_N + DEV_N) / (1 - ATTRITION))
    out["generate_candidates"] = gen
    # Owner time, minutes (PROTOCOL.md §4.3).
    owner = {"decisions_table": 15, "pilot_validity_audit_40_items": 30, "judge_calibration_50_items": 38,
             "owner_written_queries_12_optional": 24, "freeze_approval": 10}
    owner["total"] = sum(owner.values())
    owner["total_without_optional"] = owner["total"] - owner["owner_written_queries_12_optional"]
    out["owner_minutes"] = owner
    # Provider spend ceiling (Gemini only). Tokens are planned upper bounds; prices are ASSUMED list prices.
    tok = {"generation_in": gen * 2500, "generation_out": gen * 150,
           "verifier_in": gen * 2700, "verifier_out": gen * 80,
           "closed_book_in": gen * 200, "closed_book_out": gen * 60,
           "judge_in": (CONFIRM_N + DEV_N) * 15 * 2200, "judge_out": (CONFIRM_N + DEV_N) * 15 * 60}
    out["tokens_planned"] = tok
    out["spend_ceiling_usd"] = 25
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
