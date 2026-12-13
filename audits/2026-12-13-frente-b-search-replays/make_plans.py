"""Front B: the search cells of each engine. Usage: python3 -I make_plans.py <plan-3116.json> <plan-prod.json>
Cell 0 of each plan is the engine's default (no research switch set)."""
import json, sys

p3116 = [
    {"name": "P60", "limit": 10, "env": {}},  # default: key prefix, RRF k 60, FTS 20
    {"name": "P10", "limit": 10, "env": {"NOX_FUSION_KEY": "prefix", "NOX_RRF_K": "10"}},
    {"name": "I60", "limit": 10, "env": {"NOX_FUSION_KEY": "id"}},
    {"name": "I10", "limit": 10, "env": {"NOX_FUSION_KEY": "id", "NOX_RRF_K": "10"}},
    {"name": "D", "limit": 10, "env": {"NOX_FUSION_KEY": "id", "NOX_RRF_W_FTS": "0"}},
    {"name": "P60_L5", "limit": 5, "env": {}},
    {"name": "P10_L5", "limit": 5, "env": {"NOX_FUSION_KEY": "prefix", "NOX_RRF_K": "10"}},
    {"name": "I60_L5", "limit": 5, "env": {"NOX_FUSION_KEY": "id"}},
    {"name": "I10_L5", "limit": 5, "env": {"NOX_FUSION_KEY": "id", "NOX_RRF_K": "10"}},
    {"name": "P60_noL3", "limit": 10, "env": {"NOX_DEDUP_SKIP": "L3"}},
    {"name": "I60_noL3", "limit": 10, "env": {"NOX_FUSION_KEY": "id", "NOX_DEDUP_SKIP": "L3"}},
]
for kp, key in (("p", "prefix"), ("i", "id")):
    for F in (20, 40, 80):
        for L in (10, 20, 40):
            if (F, L) == (20, 10):
                continue  # = P60 / I60
            p3116.append({"name": f"G{kp}_F{F}_L{L}", "limit": L,
                          "env": {"NOX_FUSION_KEY": key, "NOX_FTS_CANDIDATES": str(F)}})
pprod = [{"name": "P60", "limit": 10, "env": {}}, {"name": "P60_L5", "limit": 5, "env": {}},
         {"name": "P60_L20", "limit": 20, "env": {}}, {"name": "P60_L40", "limit": 40, "env": {}}]
names = [c["name"] for c in p3116]
assert len(names) == len(set(names))
json.dump(p3116, open(sys.argv[1], "w"), indent=1)
json.dump(pprod, open(sys.argv[2], "w"), indent=1)
print(f"{len(p3116)} cells (3.11.6), {len(pprod)} cells (prod)")
