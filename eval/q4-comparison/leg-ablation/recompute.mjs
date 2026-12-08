// Offline recomputer of the leg-ablation study (PROTOCOL.md §3 "Depths and replay rules", §4 R-*, L-*-p).
//
// Pure: no database, no package import. The caller passes the leg lists read from a valid A0 trace (ids in
// the order they entered the package's fusion), a row lookup (id -> {source_file, chunk_text, chunk_type,
// section}) and the package's own `dedupe` function. The arithmetic below mirrors searchHybrid() of
// nox-mem 3.11.5 (`search.ts:898-950`) statement by statement, so that at W = 1, k = 60 it must reproduce
// A0's final list exactly (offline parity gate, §6):
//   * lists are walked in the package's order: every FTS batch, then the dense batch;
//   * key = source_file + "::" + chunk_text.substring(0, 50) (JavaScript, UTF-16 code units);
//   * the first occurrence of a key is its representative; every occurrence adds w * 1 / (k + rank + 1),
//     rank from zero, accumulated in walk order;
//   * match_type: fts / semantic / hybrid by the package's rule;
//   * fused order: stable sort by descending RRF (ties keep first insertion);
//   * cut to max(3n, 15); score = Math.round(rrf * 1000 * 100) / 100; then a fresh dedupe on that order.

export function rrfScore(rank, k = 60) {
  return 1 / (k + rank + 1);
}

export function fusionKey(row) {
  return `${row.source_file}::${row.chunk_text.substring(0, 50)}`;
}

/**
 * @param lists  [{kind: "fts" | "dense", ids: number[]}], in the package's batch order (fts first, dense last)
 * @param params {k, wFts, wSem}
 * @param rowOf  id -> row
 * @returns      [{key, id, rrf, match_type, ids}] in fused order
 */
export function fuse(lists, params, rowOf) {
  const { k, wFts, wSem } = params;
  const denseAt = lists.findIndex((l) => l.kind === "dense");
  if (denseAt >= 0 && denseAt !== lists.length - 1) throw new Error("the dense batch must be the last list");
  const scoreMap = new Map();
  lists.forEach((list) => {
    const isSemanticBatch = list.kind === "dense";
    list.ids.forEach((id, rank) => {
      const row = rowOf(id);
      if (!row) throw new Error(`row ${id} not found`);
      const key = fusionKey(row);
      const existing = scoreMap.get(key);
      const scoreInc = (isSemanticBatch ? wSem : wFts) * rrfScore(rank, k);
      if (existing) {
        existing.rrf += scoreInc;
        if (!existing.ids.includes(id)) existing.ids.push(id);
        existing.saw_semantic = existing.saw_semantic || isSemanticBatch;
        if (existing.saw_semantic && (existing.match_type === "fts" || isSemanticBatch)) {
          existing.match_type = isSemanticBatch && existing.match_type === "fts" ? "hybrid" : existing.match_type;
        }
      } else {
        scoreMap.set(key, { key, id, rrf: scoreInc, saw_semantic: isSemanticBatch, match_type: isSemanticBatch ? "semantic" : "fts", ids: [id] });
      }
    });
  });
  for (const v of scoreMap.values()) {
    if (v.saw_semantic && v.match_type !== "semantic") v.match_type = "hybrid";
  }
  // Array.prototype.sort is stable (ES2019): equal RRF keeps first insertion.
  return Array.from(scoreMap.values()).sort((a, b) => b.rrf - a.rrf);
}

/** Fused order -> cut -> score conversion -> dedupe(preDedup, limit). Returns the dedupe output. */
export function recompute(lists, params, rowOf, limit, dedupe) {
  const fused = fuse(lists, params, rowOf);
  const cut = Math.max(limit * 3, 15);
  const preDedup = fused.slice(0, cut).map((v) => {
    const r = rowOf(v.id);
    return {
      id: v.id, source_file: r.source_file, chunk_text: r.chunk_text, chunk_type: r.chunk_type,
      section: r.section ?? null, match_type: v.match_type, score: Math.round(v.rrf * 1000 * 100) / 100,
    };
  });
  const final = dedupe(preDedup, limit);
  return { fused, preDedup, final };
}
