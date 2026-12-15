// Document drift check helper (PROTOCOL.md §4, last paragraph). Re-embeds texts with the package's own
// document path (nox-mem 3.11.5 embedDocument, RETRIEVAL_DOCUMENT) and writes float32 vectors as base64.
// Usage: node drift_embed.mjs --pkg P --in items.json --out vectors.json
// items.json: [{"i": n, "store_key": "...", "text": "..."}]. Every provider call is reserved in the ledger
// (env LME_LEDGER, LME_PHASE); a refusal stops the run. The API key is read from the environment by the
// package and is never written anywhere; error strings are scrubbed of it.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const arg = (k) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : null; };
const die = (m) => { console.error(`drift_embed: ${m}`); process.exit(2); };
const key = process.env.GEMINI_API_KEY;
if (!key) die("GEMINI_API_KEY not in the environment");
const scrub = (s) => String(s ?? "").split(key).join("***").replace(/key=[^&\s"]+/g, "key=***");
const here = path.dirname(fileURLToPath(import.meta.url));
const pkg = path.resolve(arg("pkg") ?? die("--pkg required"));
const version = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
if (version !== "3.11.5") die(`needs nox-mem 3.11.5, got ${version}`);
const { LedgerRefusal, openLedger } = await import(pathToFileURL(path.join(here, "..", "lme-s", "ledger.mjs")).href);
const items = JSON.parse(fs.readFileSync(arg("in") ?? die("--in required"), "utf8"));

let ledger = null;
let cur = null;
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => {
  const u = String(url);
  if (!u.includes(":embedContent")) die("unexpected provider call (not embedContent)");
  const body = typeof init?.body === "string" ? init.body : die("provider call with a body that cannot be sized");
  if (!body.includes("RETRIEVAL_DOCUMENT")) die("an embedding that is not RETRIEVAL_DOCUMENT");
  try { cur.reserve("embed", body); } catch (e) { if (e instanceof LedgerRefusal) die(e.message); throw e; }
  return realFetch(url, init);
};
const { embedDocument } = await import(pathToFileURL(path.join(pkg, "dist", "embed.js")).href);
const out = [];
for (const it of items) {
  try {
    cur = openLedger(process.env.LME_LEDGER || null, { arm: "U1", store_key: it.store_key, phase: process.env.LME_PHASE ?? null });
  } catch (e) { die(scrub(e.message)); }
  if (!cur) die("needs a ledger (LME_LEDGER)");
  try {
    const v = await embedDocument(it.text);
    const f = v instanceof Float32Array ? v : Float32Array.from(v);
    out.push({ i: it.i, dim: f.length, b64: Buffer.from(f.buffer, f.byteOffset, f.byteLength).toString("base64") });
  } catch (e) {
    out.push({ i: it.i, error: scrub(e?.message).slice(0, 200) });
  }
}
fs.writeFileSync(arg("out") ?? die("--out required"), JSON.stringify(out));
