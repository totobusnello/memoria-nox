"""Query blocks for the same-host latency measurement (protocol v2 §12.2, added 2026-12-02).

Draws 300 of the 2,482 scored queries, stratified as the full set (240 LoCoMo, 60 LongMemEval),
seed 42, and cuts them into 6 blocks of 50 with the strata spread evenly. Each block file starts
with the same 5 warm-up queries, drawn from outside the sample and discarded in the analysis: every
arm runs as a fresh process per block, and its first searches pay for loading.

  python3 make_blocks.py <queries-rc4-all.jsonl> <out dir>
"""
import hashlib
import json
import random
import sys
from pathlib import Path

SEED, N_LOCOMO, N_LME, BLOCKS, WARMUP = 42, 240, 60, 6, 5

src, out = Path(sys.argv[1]), Path(sys.argv[2])
qs = [json.loads(l) for l in src.open() if l.strip()]
if len(qs) != 2482:
    sys.exit(f"expected 2,482 queries, got {len(qs)}")
rng = random.Random(SEED)
loc = [q for q in qs if q["dataset"] == "locomo"]
lme = [q for q in qs if q["dataset"] == "longmemeval"]
s_loc, s_lme = rng.sample(loc, N_LOCOMO), rng.sample(lme, N_LME)
taken = {q["question_id"] for q in s_loc + s_lme}
warm = rng.sample([q for q in qs if q["question_id"] not in taken], WARMUP)
out.mkdir(parents=True, exist_ok=True)
per_loc, per_lme = N_LOCOMO // BLOCKS, N_LME // BLOCKS
manifest = {"seed": SEED, "source": src.name, "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            "warmup": [q["question_id"] for q in warm], "blocks": []}
for b in range(BLOCKS):
    block = s_loc[b * per_loc:(b + 1) * per_loc] + s_lme[b * per_lme:(b + 1) * per_lme]
    rng.shuffle(block)
    p = out / f"b{b}.jsonl"
    p.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in warm + block))
    manifest["blocks"].append({"file": p.name, "queries": [q["question_id"] for q in block],
                               "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))
print(f"{BLOCKS} blocks x {per_loc + per_lme} + {WARMUP} warm-up -> {out}")
