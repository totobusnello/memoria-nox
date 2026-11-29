#!/usr/bin/env node
// N-prod arm of protocol v2: nox-mem through its production code path, in an isolated store.
//
//   node rc5/noxprod_arm.mjs ingest --pkg <nox-mem package dir> --store DIR --docs smoke|full [--limit N]
//   node rc5/noxprod_arm.mjs search --pkg <dir> --store DIR --queries FILE --out FILE [--fetch 50] [--limit N]
//   --conv <conv-id> (both commands): scoped sensitivity. Ingest only that LoCoMo conversation's documents
//   into DIR (one isolated store per conversation) and search only that conversation's queries, so the
//   production search runs unchanged on exactly the conversation's documents (it has no filter of its own).
//
// Ingest writes each corpus document to DIR/ws/corpus/<n>.md and calls the package's own
// ingestFile() (which chunks and embeds as the CLI does). Search calls searchHybrid(), the function
// behind the package's HTTP /api/search, with trackAccess=false (no access-count feedback during the
// benchmark; declared). The store is DIR/nox.db; the production database is never opened: NOX_DB_PATH
// and OPENCLAW_WORKSPACE are set before the package is imported, and the script refuses to run if
// NOX_DB_PATH would resolve outside DIR.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "../../..");
const DATA = path.join(path.resolve(process.env.DATA_ROOT || ROOT), "eval/q4-comparison/cache");

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i > 0 ? process.argv[i + 1] : def;
}
const cmd = process.argv[2];
const pkg = path.resolve(arg("pkg"));
const store = path.resolve(arg("store"));
const limit = parseInt(arg("limit", "0"), 10);
const conv = arg("conv");

fs.mkdirSync(path.join(store, "ws", "corpus"), { recursive: true });
process.env.NOX_DB_PATH = path.join(store, "nox.db");
process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");
process.env.NOX_ALLOW_PROD_INGEST = "1"; // the large-DB guard protects production; this store is isolated
if (!process.env.GEMINI_API_KEY) throw new Error("GEMINI_API_KEY missing");

const sha256 = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const gitSha = () => {
  const s = execSync(`git -C ${ROOT} rev-parse HEAD`).toString().trim();
  const d = execSync(`git -C ${ROOT} status --porcelain -- eval/q4-comparison/rc5`).toString().trim();
  return s + (d ? "+dirty" : "");
};
const pkgVersion = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"))).version;
const pkgFiles = Object.fromEntries(["search.js", "search-expansion.js", "ingest.js", "embed.js", "db.js"]
  .map((f) => [f, sha256(path.join(pkg, "dist", f))]));
const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);

function loadCorpus() {
  const docs = [];
  for (const n of ["locomo.jsonl", "longmemeval.jsonl"])
    for (const l of fs.readFileSync(path.join(DATA, n), "utf8").split("\n")) if (l.trim()) docs.push(JSON.parse(l));
  return docs;
}

// same stratified smoke set as rc5/mem0_arm.py (protocol §5), selected by id from the Python output
function smokeIds() {
  const p = path.join(store, "smoke-ids.json");
  if (!fs.existsSync(p)) throw new Error(`${p} missing: write it from mem0_arm.smoke_selection()`);
  return new Set(JSON.parse(fs.readFileSync(p, "utf8")));
}

async function ingest() {
  const logPath = path.join(store, "ingest.jsonl");
  if (fs.existsSync(logPath) && fs.statSync(logPath).size) throw new Error("ingest.jsonl exists: refusing to ingest twice");
  let docs = loadCorpus();
  if (arg("docs") === "smoke") { const ids = smokeIds(); docs = docs.filter((d) => ids.has(d.id)); }
  if (conv) docs = docs.filter((d) => d.dataset === "locomo" && d.conversation_id === conv);
  if (!docs.length) throw new Error("no documents selected");
  if (limit) docs = docs.slice(0, limit);
  const { ingestFile } = await imp("ingest.js");
  const { getDb } = await imp("db.js");
  const db = getDb();
  const dbFile = db.name || process.env.NOX_DB_PATH;
  if (!path.resolve(dbFile).startsWith(store)) throw new Error(`DB ${dbFile} is outside the store`);
  const map = {};
  const out = fs.createWriteStream(logPath);
  out.write(JSON.stringify({ meta: { arm: "N-prod", pkg_version: pkgVersion, pkg_files_sha256: pkgFiles, commit: gitSha(), docs: arg("docs"), conv: conv ?? null, n_docs: docs.length,
    db: dbFile, started_at: new Date().toISOString(),
    corpus_sha256: Object.fromEntries(["locomo.jsonl", "longmemeval.jsonl"].map((n) => [n, sha256(path.join(DATA, n))])) } }) + "\n");
  for (let i = 0; i < docs.length; i++) {
    const d = docs[i];
    const rel = path.join("corpus", `${String(i).padStart(5, "0")}.md`);
    const file = path.join(store, "ws", rel);
    fs.writeFileSync(file, d.text + "\n");
    map[rel] = d.id;
    const t = Date.now();
    let rec = { i: i + 1, chunk_id: d.id, dataset: d.dataset, chars: d.text.length, file: rel };
    try {
      const r = await ingestFile(file);
      const ids = r?.inserted || [];
      const rows = ids.length ? db.prepare(`SELECT id, length(chunk_text) AS n FROM chunks WHERE id IN (${ids.map(() => "?").join(",")})`).all(...ids) : [];
      let vec = null;
      try { vec = ids.length ? db.prepare(`SELECT count(*) AS n FROM vec_chunk_map WHERE chunk_id IN (${ids.map(() => "?").join(",")})`).get(...ids).n : 0; } catch { vec = null; }
      rec = { ...rec, chunks: ids.length, indexed_chars: rows.reduce((s, x) => s + x.n, 0), embedded_chunks: vec, error: null };
    } catch (e) {
      rec = { ...rec, chunks: 0, indexed_chars: 0, error: String(e).slice(0, 300) };
    }
    rec.s = (Date.now() - t) / 1000;
    out.write(JSON.stringify(rec) + "\n");
    if ((i + 1) % 200 === 0) console.log(`[N-prod] ${i + 1}/${docs.length}`);
  }
  out.end();
  fs.writeFileSync(path.join(store, "file-map.json"), JSON.stringify(map));
  const vec = db.prepare("SELECT (SELECT count(*) FROM chunks) AS chunks").get();
  console.log(JSON.stringify({ arm: "N-prod", ...vec }));
}

async function search() {
  const map = JSON.parse(fs.readFileSync(path.join(store, "file-map.json"), "utf8"));
  const { searchHybrid } = await imp("search.js");
  const { getDb } = await imp("db.js");
  const db = getDb();
  const before = db.prepare("SELECT count(*) AS n, total(id) AS s FROM chunks").get();
  let qs = fs.readFileSync(arg("queries"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
  if (conv) qs = qs.filter((q) => q.dataset === "locomo" && q.question_id.split("::")[0] === conv);
  if (limit) qs = qs.slice(0, limit);
  const fetch = parseInt(arg("fetch", "50"), 10);
  const toId = (r) => {
    const rel = path.relative(path.join(store, "ws"), path.resolve(path.join(store, "ws"), r.source_file));
    const id = map[rel] ?? map[r.source_file];
    if (!id) throw new Error(`result source_file not in corpus map: ${r.source_file}`);
    return id;
  };
  const out = [];
  for (const q of qs) {
    const t = Date.now();
    const rec = { dataset: q.dataset, category: q.category_name, question_id: q.question_id, query: q.question,
      gold_chunk_ids: q.gold_chunk_ids, k: 10, error: null };
    try {
      const res = await searchHybrid(q.question, 10, false, undefined, { surface: "eval" });
      rec.results = res.slice(0, 10).map((r) => ({ id: toId(r), score: r.score ?? r.rank ?? null }));
      if (fetch > 10) rec.results_fetch = (await searchHybrid(q.question, fetch, false, undefined, { surface: "eval" })).map((r) => ({ id: toId(r), score: r.score ?? null }));
    } catch (e) {
      rec.results = []; rec.error = String(e).slice(0, 300);
    }
    rec.latency_ms = Date.now() - t;
    out.push(rec);
  }
  const after = db.prepare("SELECT count(*) AS n, total(id) AS s FROM chunks").get();
  if (before.n !== after.n || before.s !== after.s) throw new Error("search changed the chunks table");
  const meta = { system: "nox-mem", arm: conv ? "N-prod-s" : "N-prod", conv: conv ?? null, pkg_version: pkgVersion, pkg_files_sha256: pkgFiles, commit: gitSha(), n_queries: out.length,
    n_errors: out.filter((r) => r.error).length, queries_sha256: sha256(arg("queries")), track_access: false,
    chunks_unchanged: true, started_at: new Date().toISOString(),
    env_switches: Object.fromEntries(Object.entries(process.env).filter(([k]) => /^NOX_(ABL_|DISABLE_|SALIENCE_MODE|ENABLE_)/.test(k))),
    expansion_enabled_meta: (() => { try { return db.prepare("SELECT value FROM meta WHERE key = 'expansion_enabled'").get()?.value ?? null; } catch { return null; } })(),
    ablation_manifest: fs.existsSync(path.join(pkg, "ABLATION.json")) ? JSON.parse(fs.readFileSync(path.join(pkg, "ABLATION.json"), "utf8")) : null };
  fs.writeFileSync(arg("out"), JSON.stringify({ meta, queries: out }));
  console.log(JSON.stringify({ arm: "N-prod", n_queries: meta.n_queries, n_errors: meta.n_errors }));
}

if (cmd === "ingest") await ingest();
else if (cmd === "search") await search();
else throw new Error("usage: ingest|search");
