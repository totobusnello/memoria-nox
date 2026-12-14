#!/usr/bin/env python3
"""Ruler v4 diagnostic sizing, deterministic (no data, no provider): writes the planning JSON that PROTOCOL.md §4 and
§8 cite. CI re-runs it and diffs the committed JSON, so a number in the protocol cannot drift from its formula.

v1 (2026-12-14) is descriptive: no adoption rule, no hypothesis test, so no McNemar sample size and no Holm step.
What a reader needs instead is how wide the intervals will be:

1. Paired difference in proportions between two cells on the same items, 95% half-width under the null-ish planning
   case (difference near 0): z * sqrt(p_d / n), with p_d the share of discordant pairs. Pooled (n = all items) and per
   stratum (n = one stratum's items). Check value: n 240, p_d 0.20 gives 0.0566.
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
CELLS_PER_L = 4 + 1         # 2 x 2 factorial + the L3 confound cell
CELLS_L5_EXTRA = 1          # the FTS-pool confound cell, L = 5 only
JUDGED_PER_QUERY = 20       # planned upper bound: distinct delivered results pooled over all cells and both L
SPEND_CEILING_USD = 10
PRICE_IN_PER_M = 0.10       # ASSUMED gemini-2.5-flash-lite list price, USD per million input tokens
PRICE_OUT_PER_M = 0.40      # ASSUMED, output


def paired_halfwidth(n, p_d, z=Z95):
    """95% half-width of a paired difference in proportions when the difference is near 0."""
    return round(z * math.sqrt(p_d / n), 4)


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
    gen = math.ceil(n / (1 - ATTRITION))
    out["generate_candidates"] = gen
    out["pilot_items"] = pilot
    out["cells_per_query"] = {"L5": CELLS_PER_L + CELLS_L5_EXTRA, "L10": CELLS_PER_L,
                              "production_dist_parity_cells_per_L": 2}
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
