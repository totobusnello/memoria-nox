#!/usr/bin/env python3
"""Every four-decimal number in RESULTS.md must be round(x, 4) of a float in results.json or full-report.json."""
import json, re, sys, os
D = os.path.dirname(os.path.abspath(__file__))
vals = set()
def walk(o):
    if isinstance(o, dict): [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
    elif isinstance(o, float):
        vals.add(f"{o:.4f}"); vals.add(f"{-o:.4f}")
for f in ("results.json", "full-report.json"): walk(json.load(open(f"{D}/results-full/{f}")))
txt = open(f"{D}/RESULTS.md").read()
bad = sorted({m for m in re.findall(r"(?<![\d.])-?\d\.\d{4}(?!\d)", txt) if m.lstrip("-") not in {v.lstrip("-") for v in vals} and m not in vals})
print("checked; not found in JSON:", bad); sys.exit(1 if bad else 0)
