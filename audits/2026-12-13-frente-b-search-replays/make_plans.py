"""Front B: the search cells of each engine.
Usage: python3 -I make_plans.py <plan-3116.json> <plan-prod.json> [<plan-salience.json> [<plan-mech.json>]]
Cell 0 of each plan is the engine's default (no research switch set; salience at production's `active`).
The salience plan (add-on arm, requested after the main run) runs on the 3.11.6 copy: default vs NOX_SALIENCE_MODE=shadow
(computed, not applied), at limit 10 and at the MCP's limit 5."""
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
if len(sys.argv) > 3:
    psal = [{"name": "P60", "limit": 10, "env": {}}, {"name": "S60", "limit": 10, "env": {"NOX_SALIENCE_MODE": "shadow"}},
            {"name": "P60_L5", "limit": 5, "env": {}}, {"name": "S60_L5", "limit": 5, "env": {"NOX_SALIENCE_MODE": "shadow"}}]
    json.dump(psal, open(sys.argv[3], "w"), indent=1)
    print(f"{len(psal)} cells (salience arm, 3.11.6)")
if len(sys.argv) > 4:
    # mechanism check (post hoc, after the salience arm): is the loss of a deeper FTS SQL pool the boost re-sort with
    # salience? The same depth cells with salience shadow; and depth L20 with salience shadow.
    sh = {"NOX_SALIENCE_MODE": "shadow"}
    pmech = [{"name": "P60", "limit": 10, "env": {}},
             {"name": "S_F40_L10", "limit": 10, "env": {**sh, "NOX_FTS_CANDIDATES": "40"}},
             {"name": "S_F80_L10", "limit": 10, "env": {**sh, "NOX_FTS_CANDIDATES": "80"}},
             {"name": "S_F20_L20", "limit": 20, "env": dict(sh)}]
    json.dump(pmech, open(sys.argv[4], "w"), indent=1)
    print(f"{len(pmech)} cells (mechanism check, 3.11.6)")
