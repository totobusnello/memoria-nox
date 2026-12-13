// Front B, 2026-12-13: run every search cell of one engine against ONE isolated copy, in one process.
//
// Runs the engine's own searchHybrid (production dist or nox-mem 3.11.6), never a reimplementation. The research
// switches of 3.11.6 are read at call time, so a cell is just an env overlay set before each call.
// Query vectors are FROZEN: computed once by fb_embed.mjs and served through the engine's own test seam
// (__setEmbedForTests), so every cell sees the same vector and the dense leg runs the real KNN.
//
// Usage: NOX_DB_PATH=<copy> OPENCLAW_WORKSPACE=<dir> [FB_TRACE=<file>] \
//          node fb_run.mjs <dist> <ruler.jsonl> <emb.json> <plan.json> <out.json>
// plan.json: [{ "name": "P60", "limit": 10, "env": { "NOX_FUSION_KEY": "prefix", ... } }, ...]; cell 0 is the
// default: it runs once as a discarded warm-up and again at the end (recheck).
// FB_TRACE (3.11.6 only): NOX_SEARCH_TRACE path. After each search the appended line is read, reduced to ids, ranks,
// list names, leg states and counts (no query text, no key strings, no FTS match strings), and the file truncated;
// the file is deleted before exit. The output is private (ids) and stays on the research host.
import { readFileSync, writeFileSync, existsSync, truncateSync, unlinkSync } from "node:fs";
import { performance } from "node:perf_hooks";

const [DIST, RULER, EMB, PLAN, OUT] = process.argv.slice(2);
if (!OUT) { console.error("usage: fb_run.mjs <dist> <ruler.jsonl> <emb.json> <plan.json> <out.json>"); process.exit(2); }
if (!process.env.NOX_DB_PATH || !process.env.OPENCLAW_WORKSPACE) {
  console.error("NOX_DB_PATH and OPENCLAW_WORKSPACE must be set explicitly"); process.exit(2);
}
const TRACE = process.env.FB_TRACE || null;
const SWITCHES = ["NOX_FUSION_KEY", "NOX_RRF_K", "NOX_RRF_W_FTS", "NOX_RRF_W_SEM", "NOX_FTS_CANDIDATES",
  "NOX_DEDUP_SKIP", "NOX_SEARCH_TRACE", "NOX_SALIENCE_MODE"];
// Each switch is restored to its value at process start before every cell (NOX_SALIENCE_MODE starts at production's
// `active`; the research switches start unset, so for them this is the same as deleting them).
const BASE = Object.fromEntries(SWITCHES.map((k) => [k, process.env[k]]));
const restoreBase = () => {
  for (const k of SWITCHES) { if (BASE[k] === undefined) delete process.env[k]; else process.env[k] = BASE[k]; }
};

const { searchHybrid, formatResultsForAgent } = await import(`${DIST}/search.js`);
const embed = await import(`${DIST}/embed.js`);

const rows = readFileSync(RULER, "utf8").trim().split("\n").map((l) => JSON.parse(l))
  .filter((r) => r.status === "accepted" || r.status === "accepted_marginal");
const emb = JSON.parse(readFileSync(EMB, "utf8"));
const plan = JSON.parse(readFileSync(PLAN, "utf8"));

const frozen = new Map();
for (const r of rows) {
  const v = emb[String(r.query_id)];
  if (!v) { console.error(`no frozen vector for Q${r.query_id}`); process.exit(3); }
  frozen.set(r.query.trim(), new Float32Array(v));
}
let seamCalls = 0, seamMisses = 0;
embed.__setEmbedForTests(async (text) => {
  seamCalls++;
  const v = frozen.get(text);
  if (!v) { seamMisses++; throw new Error("frozen vector missing"); }
  return v;
});

// The engine's MCP renderer, rebuilt with per-result delivered lengths; the rebuilt string must EQUAL the engine's.
function mcpDelivered(results, budget = 24000, minPer = 400) {
  if (results.length === 0) return { text: "No results found.", delivered: [] };
  let used = 0;
  const delivered = [];
  const text = results.map((r, i) => {
    const tag = r.match_type ? ` [${r.match_type}]` : "";
    const idPart = r.id != null ? ` · chunk ${r.id}` : "";
    const datePart = r.source_date ? ` · ${r.source_date}` : "";
    const head = `#${i + 1} [${r.score}${tag}] ${r.source_file}${idPart}${datePart}`;
    const room = Math.max(minPer, budget - used);
    let body = r.chunk_text;
    let d = body.length;
    if (body.length > room) {
      const how = r.id != null ? `nox_mem_get with id ${r.id}` : "open the source file";
      body = `${body.slice(0, room)}\n[cut at ${room} of ${r.chunk_text.length} characters: ${how} returns the rest]`;
      d = room;
    }
    used += body.length;
    delivered.push(d);
    return `${head}\n${body}`;
  }).join("\n\n---\n\n");
  return { text, delivered };
}

const token = (s) => (/^[a-z_]+$/.test(String(s)) ? String(s) : String(s).split(/[:\s]/)[0].replace(/[^a-z_]/g, ""));
function sanitize(rec) {
  const leg = (t) => ({
    states: t.states, notes: (t.notes || []).map(token), rows: (t.attempts || []).map((a) => a.rows),
    errors: (t.attempts || []).filter((a) => a.error).length, n_cand: (t.candidates || []).length, returned: t.returned,
  });
  return {
    limit: rec.limit, switches: rec.switches,
    expansion: { skipped: rec.expansion?.skipped ?? null, n_variants: (rec.expansion?.variants || []).length },
    fts: (rec.fts || []).map(leg),
    dense: rec.dense ? {
      states: rec.dense.states, notes: (rec.dense.notes || []).map(token), k: rec.dense.k, kClamp: rec.dense.kClamp ?? null,
      n_cand: (rec.dense.candidates || []).length, returned: rec.dense.returned, fallback: !!rec.dense.fallbackFts,
    } : null,
    keys: rec.fusion.keys.map((k) => ({ rep: k.representativeId, ids: k.mergedIds, c: k.contributions.map((c) => [c.list, c.rank]), f: k.fused })),
    preDedupCut: rec.fusion.preDedupCut, preDedupIds: rec.fusion.preDedupIds,
    dedupe: rec.dedupe ? rec.dedupe.layers.map((l) => ({ layer: l.layer, skipped: l.skipped, dropped: l.dropped.map((d) => [d.id, d.reason]) })) : null,
    final: rec.final,
  };
}

async function one(cell, r) {
  restoreBase();
  for (const [k, v] of Object.entries(cell.env || {})) process.env[k] = String(v);
  if (TRACE) { process.env.NOX_SEARCH_TRACE = TRACE; if (existsSync(TRACE)) truncateSync(TRACE, 0); }
  const salienceMode = process.env.NOX_SALIENCE_MODE ?? null;
  const s0 = seamCalls, m0 = seamMisses;
  const t0 = performance.now();
  let results = [], error = null;
  try {
    results = await searchHybrid(r.query, cell.limit, false, { surface: "eval", agent: "golden-set-v2" });
  } catch (e) { error = String(e && e.message || e).slice(0, 120); }
  const latency = performance.now() - t0;
  let trace = null;
  if (TRACE && existsSync(TRACE)) {
    const lines = readFileSync(TRACE, "utf8").trim().split("\n").filter(Boolean);
    if (lines.length !== 1) throw new Error(`expected one trace line, got ${lines.length}`);
    trace = sanitize(JSON.parse(lines[0]));
    truncateSync(TRACE, 0);
  }
  const mcp = mcpDelivered(results);
  const engineText = formatResultsForAgent(results);
  return {
    cell: cell.name, query_id: r.query_id, salience_mode: salienceMode, ids: results.map((x) => x.id), match_types: results.map((x) => x.match_type),
    lens_utf16: results.map((x) => x.chunk_text.length), latency_ms: +latency.toFixed(2), error,
    seam_calls: seamCalls - s0, seam_misses: seamMisses - m0,
    mcp_delivered_utf16: mcp.delivered, mcp_rebuild_equal: mcp.text === engineText, mcp_text_len: engineText.length,
    trace,
  };
}

const out = { engine_dist: DIST, n_queries: rows.length, cells: plan.map((c) => ({ name: c.name, limit: c.limit, env: c.env || {} })),
  warmup: [], runs: [], recheck: [] };
const t0 = Date.now();
for (const r of rows) out.warmup.push((await one(plan[0], r)).ids);
rows.forEach((r, qi) => { r._qi = qi; });
for (const r of rows) {
  for (let j = 0; j < plan.length; j++) {
    const cell = plan[(j + r._qi) % plan.length];
    const rec = await one(cell, r);
    out.runs.push(rec);
    if (rec.error) console.error(`Q${r.query_id} ${cell.name} ERROR ${rec.error}`);
  }
  process.stdout.write(`.`);
}
for (const r of rows) { const rec = await one(plan[0], r); rec.trace = null; out.recheck.push(rec); }
if (TRACE && existsSync(TRACE)) unlinkSync(TRACE);
restoreBase();
out.seam_calls = seamCalls; out.seam_misses = seamMisses; out.wall_s = Math.round((Date.now() - t0) / 1000);
writeFileSync(OUT, JSON.stringify(out));
const errs = out.runs.filter((x) => x.error).length;
const rebuildBad = out.runs.filter((x) => !x.mcp_rebuild_equal).length;
console.log(`\n${out.runs.length} searches, ${errs} errors, seam calls ${seamCalls}, misses ${seamMisses}, ` +
  `MCP rebuild mismatches ${rebuildBad}, wall ${out.wall_s}s -> ${OUT}`);
process.exit(errs || seamMisses ? 1 : 0);
