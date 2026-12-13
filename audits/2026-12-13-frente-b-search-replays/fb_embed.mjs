// Front B, 2026-12-13: compute each scorable ruler query's vector ONCE with the real provider, through the
// engine's own embedText (gemini-embedding-001, RETRIEVAL_QUERY), so every search cell later sees the same vector.
// Usage: NOX_DB_PATH=<copy> GEMINI_API_KEY=... node fb_embed.mjs <dist> <ruler.jsonl> <out.json>
// Output (private, research host only): { "<query_id>": [3072 floats] }. No query text is written.
import { readFileSync, writeFileSync } from "node:fs";

const [DIST, RULER, OUT] = process.argv.slice(2);
if (!DIST || !RULER || !OUT) { console.error("usage: fb_embed.mjs <dist> <ruler.jsonl> <out.json>"); process.exit(2); }
if (!process.env.NOX_DB_PATH) { console.error("NOX_DB_PATH must point at an isolated copy"); process.exit(2); }

const { embedText } = await import(`${DIST}/embed.js`);
const rows = readFileSync(RULER, "utf8").trim().split("\n").map((l) => JSON.parse(l))
  .filter((r) => r.status === "accepted" || r.status === "accepted_marginal");

const out = {};
let failed = 0;
for (const r of rows) {
  try {
    const v = await embedText(r.query.trim());
    out[String(r.query_id)] = Array.from(v);
  } catch (e) {
    failed++;
    console.error(`Q${r.query_id} embed failed: ${String(e && e.message || e).slice(0, 80)}`);
  }
}
writeFileSync(OUT, JSON.stringify(out));
const dims = [...new Set(Object.values(out).map((v) => v.length))];
console.log(`${Object.keys(out).length} of ${rows.length} vectors, dims ${dims.join(",")}, failed ${failed}`);
process.exit(failed ? 1 : 0);
