#!/usr/bin/env python3
"""Ruler v4 diagnostic sizing, deterministic (no data, no provider): writes the planning JSON that PROTOCOL.md §4 and
§8 cite. CI re-runs it and diffs the committed JSON, so a number in the protocol cannot drift from its formula.

v1 (2026-12-14) is descriptive: no adoption rule, no hypothesis test, so no McNemar sample size and no Holm step.
What a reader needs instead is how wide the intervals will be:

1. Paired difference in proportions between two cells on the same items, 95% half-width under the null-ish planning
   case (difference near 0): z * sqrt(p_d / n), with p_d the share of discordant pairs. Pooled (n = all items) and per
   stratum (n = one stratum's items). Check value: n 240, p_d 0.20 gives 0.0566.
   v1.1 (Grok round 2, R2-3): the width of EVERY view the report shows, at p_d 0.20 (all levels pooled 360, headline
   L1 + L2 pooled 240, one level pooled 120, per stratum 60, headline per stratum 40, stratum x level 20), and the
   interaction under the stated assumption that its two contrasts are uncorrelated (sqrt(2) x the contrast width).
   That last one is an approximation, not a bound; the protocol's family bootstrap gives the real widths.
2. Allocation: equal per stratum (the diagnostic reports per stratum).
3. Items to generate at the planned attrition, owner minutes, and a token and spend estimate under ASSUMED list prices
   (not checked; the protocol's per-call tally and stop rule bind, not this estimate).
"""
import json, math, sys
from statistics import NormalDist

Z95 = NormalDist().inv_cdf(0.975)

STRATA = ("personal-doc", "ocr-cache", "notes-entities", "session", "import", "other")
PER_STRATUM = 60
PILOT_PER_STRATUM = 6
ATTRITION = 0.30            # share of generated items the validity filter is planned to drop (stage 0 measures it)
LEVELS = ("L0", "L1", "L2")  # one third each; the headline is L1 + L2
CELLS_PER_L = 4 + 2         # 2 x 2 factorial + the L3 confound pair (P0S0 and P1S0, both with L3 skipped)
DIST_PARITY_CELLS_PER_L = 4  # the production dist at all four factorial cells (R2-2)
CELLS_L5_EXTRA = 1          # the FTS-pool confound cell, L = 5 only
JUDGED_PER_QUERY = 20       # planned upper bound: distinct delivered results pooled over all cells and both L
SPEND_CEILING_USD = 10
PRICE_IN_PER_M = 0.10       # ASSUMED gemini-2.5-flash-lite list price, USD per million input tokens
PRICE_OUT_PER_M = 0.40      # ASSUMED, output


def paired_halfwidth(n, p_d, z=Z95):
    """95% half-width of a paired difference in proportions when the difference is near 0."""
    return round(z * math.sqrt(p_d / n), 4)


def interaction_halfwidth_uncorrelated(n, p_d, z=Z95):
    """Approximate 95% half-width of a difference of two paired contrasts, ASSUMING they are uncorrelated."""
    return round(z * math.sqrt(2 * p_d / n), 4)


def views(per_stratum=PER_STRATUM):
    """Items per contrast for every view the report shows."""
    n = per_stratum * len(STRATA)
    per_level = len(LEVELS)
    headline = len(LEVELS) - 1
    return {"all_levels_pooled": n,
            "headline_pooled": n * headline // per_level,
            "one_level_pooled": n // per_level,
            "all_levels_per_stratum": per_stratum,
            "headline_per_stratum": per_stratum * headline // per_level,
            "stratum_x_level": per_stratum // per_level}


def allocate(per_stratum):
    return {s: per_stratum for s in STRATA}


def main():
    n = PER_STRATUM * len(STRATA)
    pilot = PILOT_PER_STRATUM * len(STRATA)
    out = {"inputs": {"strata": list(STRATA), "per_stratum": PER_STRATUM, "pilot_per_stratum": PILOT_PER_STRATUM,
                      "attrition_planned": ATTRITION, "judged_per_query_planned": JUDGED_PER_QUERY,
                      "price_in_per_m_assumed": PRICE_IN_PER_M, "price_out_per_m_assumed": PRICE_OUT_PER_M}}
    out["items"] = n
    out["allocation"] = allocate(PER_STRATUM)
    out["check_n240_pd20"] = paired_halfwidth(240, 0.20)
    out["halfwidth_95"] = {f"pd{int(p * 100):02d}": {"pooled": paired_halfwidth(n, p),
                                                    "per_stratum": paired_halfwidth(PER_STRATUM, p)}
                           for p in (0.10, 0.20, 0.30)}
    out["halfwidth_95_by_view"] = {"pd": 0.20, "items": views(),
                                   "contrast": {k: paired_halfwidth(v, 0.20) for k, v in views().items()},
                                   "interaction_if_uncorrelated": {k: interaction_halfwidth_uncorrelated(v, 0.20)
                                                                   for k, v in views().items()}}
    gen = math.ceil(n / (1 - ATTRITION))
    out["generate_candidates"] = gen
    out["pilot_items"] = pilot
    out["cells_per_query"] = {"L5": CELLS_PER_L + CELLS_L5_EXTRA, "L10": CELLS_PER_L,
                              "production_dist_parity_cells_per_L": DIST_PARITY_CELLS_PER_L}
    owner = {"approve_protocol": 10, "pilot_audit_36_items": 27, "discordant_case_audit_40_pairs": 30}
    owner["total"] = sum(owner.values())
    out["owner_minutes"] = owner
    g = gen + pilot
    tok = {"generation_in": g * 2500, "generation_out": g * 150,
           "sufficiency_in": g * 400, "sufficiency_out": g * 40,
           "specificity_in": g * 2700, "specificity_out": g * 40,
           "closed_book_in": g * 200, "closed_book_out": g * 60,
           "judge_in": n * JUDGED_PER_QUERY * 2400, "judge_out": n * JUDGED_PER_QUERY * 40}
    out["tokens_planned"] = tok
    tin = sum(v for k, v in tok.items() if k.endswith("_in"))
    tout = sum(v for k, v in tok.items() if k.endswith("_out"))
    out["spend_estimate_usd_assumed_prices"] = round(tin / 1e6 * PRICE_IN_PER_M + tout / 1e6 * PRICE_OUT_PER_M, 2)
    out["spend_ceiling_usd"] = SPEND_CEILING_USD
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
