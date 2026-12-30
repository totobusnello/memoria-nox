#!/usr/bin/env python3
"""Fails (rc=1) unless the pilot shows the three arms working on the five development histories.
It says nothing about retrieval quality.   usage: verify_pilot.py pilot.json"""
import json
import sys

import common


def problems(pilot: dict) -> list:
    out = []
    for hid in map(str, common.PILOT_IDS):
        history = pilot.get("histories", {}).get(hid)
        for arm in common.ARMS:
            run = (history or {}).get("arms", {}).get(arm)
            where = f"h{hid} {arm}"
            if not run:
                out.append(f"{where}: missing")
                continue
            if run["turns_processed"] != run["turns"] or run["turns"] != history["turns"]:
                out.append(f"{where}: {run['turns_processed']} of {history['turns']} turns processed")
            if run["ingest"]["calls"] == 0 or run["search"]["calls"] == 0:
                out.append(f"{where}: meter registered no call")
            if run["ingest"]["embed_calls"] == 0:
                out.append(f"{where}: no embedding call metered")
            if arm == "MN" and run["ingest"]["llm_calls"] == 0:
                out.append(f"{where}: no LLM call metered")
            store = run["store"]
            if arm in ("N", "M0") and (store["records"], store["turns_with_record"]) != (history["turns"],) * 2:
                out.append(f"{where}: store has {store['records']} documents for {history['turns']} turns")
            if arm == "N" and store["chunks_without_vector"]:
                out.append(f"{where}: {store['chunks_without_vector']} chunks without vector")
            if store["records"] == 0:
                out.append(f"{where}: nothing stored")
            queries = run["search"]["queries"]
            if set(queries) != {"question", "probe"} or not all(q["ranked_turns"] for q in queries.values()):
                out.append(f"{where}: a search returned nothing")
            for leg in common.LEGS[arm]:
                if not any(q["max_leg_score"].get(leg, 0) > 0 for q in queries.values()):
                    out.append(f"{where}: leg {leg} gave no positive score")
    return out


if __name__ == "__main__":
    found = problems(json.loads(open(sys.argv[1]).read()))
    print("\n".join(found) if found else "pilot verified: 3 arms x 5 histories")
    sys.exit(1 if found else 0)
