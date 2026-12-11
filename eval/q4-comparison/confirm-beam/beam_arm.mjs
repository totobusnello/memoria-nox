#!/usr/bin/env node
// Driver of the BEAM confirmation study (PROTOCOL.md v2.1 §3, §6). One process per store ingest, per
// query-embedding batch and per (question, arm) search; the package's getDb() is a per-process singleton and
// its switches are read from the environment, so every NOX_* is fixed before the package is imported.
//
//   ingest --pkg P --store DIR [--fixture]
//       DIR was written by stores.py (store.json + ws/corpus/<key>.md). Ingests every file in store.json order
//       with the package's ingestFile(); every provider call is reserved first in the ledger named by
//       LME_LEDGER (../lme-s/ledger.mjs; a refusal = exit 2). Chunks left without a vector (inline cap of 20
//       per file, or an API error that stops the inline loop) are completed by the package's vectorize()
//       without `force`, also reserved, then rechecked. Checks: persisted chunk texts equal the package's own
//       preparation (sanitizeUtf8 -> redact -> chunkMarkdown) file by file and in order; exactly one finite
//       vector of the model dimension per chunk; no chunk from a file outside the store. Writes
//       DIR/snapshot.db (SQLite backup API) and DIR/ingest-report.json (measurements, identity, inventory).
//   embed-query --pkg P --queries FILE --out FILE [--fixture]
//       FILE: [{qkey, query}]. Embeds each query ONCE with the package's embedText() (RETRIEVAL_QUERY), with
//       the real provider, reserving each call; records per question the request body, endpoint path, model,
//       dimension, the vector and its sha256 (float64 little-endian, as STAGE-D).
//   search --pkg P --store DIR --out ATT --arm ARM --vector FILE --query FILE [--notrace] [--fixture]
//       Copies DIR/snapshot.db (sha256 checked against the ingest report) to ATT, checks the logical
//       identity before and after, runs ONE searchHybrid(query, 10, false, undefined, {surface: "eval"}) with
//       every provider call answered by an offline interceptor that requires the request body to equal the
//       recorded one (any other call = technical failure; there is no network path in the process), and writes
//       ATT/result.json. Exit 0 valid; 4 technical failure; 2 integrity violation.
//
// Nothing here receives gold, message ids, conversation ids or question ids: only opaque keys and text.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const EXIT = { ok: 0, integrity: 2, technical: 4 };
export const DIM = 3072;
export const FIXTURE_DIM = 8;
export const PKG_VERSION = "3.11.6";
export const PKG_INTEGRITY = "sha512-r2HJjSPdlpCJfLE13SqtcKxqZS6yrZuPTpi0QksKGwbLEbO9xaZcEso7OB4P0sGB3jqP4TKi6o5/tGSI8sJC3A==";
export const PKG_SHA1 = "efa54660e7c4fa1c4ac91e6177f87d8e9ae46867";
export const MODEL = "gemini-embedding-001";
export const DUMMY_KEY = "offline-replay-no-network";
export const LIMIT = 10;

// Per-arm search environment, exactly (PROTOCOL §3). NOX_SEARCH_TRACE is added when the trace is on.
export const ARMS = {
  B: { store: "B", env: {} },
  "C-k10": { store: "C", env: { NOX_RRF_K: "10", NOX_FUSION_KEY: "id" } },
  "C-dense": { store: "C", env: { NOX_RRF_W_FTS: "0", NOX_FUSION_KEY: "id" } },
  "C-default": { store: "C", env: {} },
  "B-k10id": { store: "B", env: { NOX_RRF_K: "10", NOX_FUSION_KEY: "id" } },
  // fixture-only: the default fusion on a store where the fusion key matters
  "fx-default": { store: "*", env: {}, fixtureOnly: true },
  "fx-k10": { store: "*", env: { NOX_RRF_K: "10" }, fixtureOnly: true },
  "fx-id": { store: "*", env: { NOX_FUSION_KEY: "id" }, fixtureOnly: true },
  "fx-wfts0": { store: "*", env: { NOX_RRF_W_FTS: "0", NOX_FUSION_KEY: "id" }, fixtureOnly: true },
};

const argv = process.argv.slice(2);
const mode = argv[0];
const arg = (n, d) => (argv.indexOf(`--${n}`) >= 0 ? argv[argv.indexOf(`--${n}`) + 1] : d);
const flag = (n) => argv.includes(`--${n}`);
const die = (code, msg) => {
  console.error(`[beam_arm] ${msg}`);
  process.exit(code);
};
export const sha256 = (x) => crypto.createHash("sha256").update(x).digest("hex");
export const vectorSha = (v) => sha256(Buffer.from(new Float64Array(v).buffer));

// Deterministic fixture embedding (no provider): 8 components from the text's sha256, unit norm.
export function fakeVector(text) {
  const h = crypto.createHash("sha256").update(text).digest();
  const v = Array.from({ length: FIXTURE_DIM }, (_, i) => (h[i] / 255) * 2 - 1 + 1e-3);
  const n = Math.hypot(...v);
  return v.map((x) => x / n);
}

export function inventory(dir) {
  const out = [];
  const walk = (d) => {
    for (const e of fs.readdirSync(d, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p);
      else if (e.isFile()) out.push([path.relative(dir, p), sha256(fs.readFileSync(p))]);
    }
  };
  walk(dir);
  return { files: out.length, sha256: sha256(JSON.stringify(out)) };
}

const tableExists = (db, name) => !!db.prepare("SELECT 1 FROM sqlite_master WHERE name = ?").get(name);
// LME_S G6 logical identity (as ../leg-ablation/stage_d_arm.mjs), streamed: one row at a time into an
// incremental sha256, every BLOB replaced by its own sha256 BEFORE serialization. (The first version passed
// whole tables to JSON.stringify with a replacer; Buffer.toJSON runs before the replacer, so blobs became
// arrays of numbers and the largest smoke store overflowed V8's maximum string length: format 2 since the smoke.)
export const IDENTITY_FORMAT = 2;
export function identity(db) {
  const h = (sql) => {
    const hash = crypto.createHash("sha256");
    if (sql) {
      for (const row of db.prepare(sql).iterate()) {
        const o = {};
        for (const [k, v] of Object.entries(row)) o[k] = Buffer.isBuffer(v) ? `sha256:${sha256(v)}` : typeof v === "bigint" ? v.toString() : v;
        hash.update(JSON.stringify(o));
        hash.update("\n");
      }
    }
    return hash.digest("hex");
  };
  const id = {
    format: IDENTITY_FORMAT,
    chunks: h("SELECT * FROM chunks ORDER BY id"),
    fts_content: h("SELECT rowid, chunk_text, source_file, chunk_type FROM chunks_fts ORDER BY rowid"),
    meta: h(tableExists(db, "meta") ? "SELECT * FROM meta ORDER BY key" : null),
    vec_map: h(tableExists(db, "vec_chunk_map") ? "SELECT * FROM vec_chunk_map ORDER BY vec_rowid" : null),
    vec_values: h(tableExists(db, "vec_chunks") ? "SELECT rowid, embedding FROM vec_chunks ORDER BY rowid" : null),
  };
  try {
    db.prepare("INSERT INTO chunks_fts(chunks_fts) VALUES('integrity-check')").run();
    id.fts_integrity = "ok";
  } catch (e) {
    id.fts_integrity = `error: ${e.message}`;
  }
  return id;
}

function checkPackage(pkg) {
  const v = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
  if (v !== PKG_VERSION) die(EXIT.integrity, `needs nox-mem ${PKG_VERSION}, got ${v}`);
  return v;
}

function envAllow(want) {
  const got = Object.fromEntries(Object.keys(process.env).filter((k) => k.startsWith("NOX_")).map((k) => [k, process.env[k]]));
  for (const [k, v] of Object.entries(want)) if (got[k] !== v) die(EXIT.integrity, `environment: ${k}=${got[k]} expected ${v}`);
  for (const k of Object.keys(got)) if (!(k in want)) die(EXIT.integrity, `forbidden environment variable set: ${k}`);
  return got;
}

async function openLedgerOrDie(tag) {
  const { LedgerRefusal, openLedger, textChars } = await import(pathToFileURL(path.join(HERE, "..", "lme-s", "ledger.mjs")).href);
  let ledger;
  try {
    ledger = openLedger(process.env.LME_LEDGER || null, tag);
  } catch (e) {
    die(EXIT.integrity, e.message);
  }
  const guarded = (fn) => {
    try {
      return fn();
    } catch (e) {
      if (e instanceof LedgerRefusal) die(EXIT.integrity, e.message);
      throw e;
    }
  };
  return { ledger, guarded, textChars };
}

// Provider interceptor for ingest / embed-query. Real mode: reserve, then the real fetch. Fixture mode: the
// deterministic fake answers (no network). Records every call.
function providerFetch({ fixture, ledger, guarded, textChars, calls, allow }) {
  const realFetch = globalThis.fetch;
  return async (url, init) => {
    const u = String(url);
    const kind = u.includes(":batchEmbedContents") ? "embed_batch" : u.includes(":embedContent") ? "embed" : "other";
    if (!allow.includes(kind)) die(EXIT.integrity, `unexpected provider call ${kind}`);
    const body = typeof init?.body === "string" ? init.body : die(EXIT.integrity, "provider call with a body that cannot be sized");
    const j = JSON.parse(body);
    const rec = { kind, t0: Date.now(), chars: textChars(body), req_chars: body.length, status: null, error: null,
      url_path: new URL(u).pathname, task: j.taskType ?? j.requests?.[0]?.taskType ?? null };
    calls.push(rec);
    if (!fixture) rec.reservation = guarded(() => ledger.reserve("embed", body));
    if (fixture) {
      rec.status = 200;
      rec.ms = 0;
      if (kind === "embed_batch") {
        return new Response(JSON.stringify({ embeddings: j.requests.map((r) => ({ values: fakeVector(r.content.parts[0].text) })) }), { status: 200 });
      }
      return new Response(JSON.stringify({ embedding: { values: fakeVector(j.content.parts[0].text) } }), { status: 200 });
    }
    try {
      const resp = await realFetch(url, init);
      rec.status = resp.status;
      rec.ms = Date.now() - rec.t0;
      return resp;
    } catch (e) {
      rec.error = String(e?.message ?? e);
      rec.ms = Date.now() - rec.t0;
      throw e;
    }
  };
}

function measure(calls) {
  const med = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : null; };
  return {
    calls: calls.length, calls_ok: calls.filter((c) => c.status === 200).length,
    calls_429: calls.filter((c) => c.status === 429).length, calls_5xx: calls.filter((c) => c.status >= 500).length,
    calls_error: calls.filter((c) => c.error).length,
    retries: calls.filter((c, i) => i > 0 && c.req_chars === calls[i - 1].req_chars && calls[i - 1].status !== 200).length,
    text_chars: calls.reduce((a, c) => a + c.chars, 0), req_chars: calls.reduce((a, c) => a + c.req_chars, 0),
    reserved_nusd: calls.reduce((a, c) => a + (c.reservation?.nusd ?? 0), 0), call_ms_median: med(calls.map((c) => c.ms ?? 0)),
  };
}

// ======================================================================================================
async function ingest() {
  const fixture = flag("fixture");
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  const pkgVersion = checkPackage(pkg);
  const meta = JSON.parse(fs.readFileSync(path.join(store, "store.json"), "utf8"));
  const dim = fixture ? FIXTURE_DIM : DIM;
  envAllow(fixture ? { NOX_EMBEDDING_DIM: String(FIXTURE_DIM) } : {});
  if (fixture && process.env.GEMINI_API_KEY !== DUMMY_KEY) die(EXIT.integrity, "fixture ingest runs with the dummy key only");
  if (!fixture && (!process.env.GEMINI_API_KEY || process.env.GEMINI_API_KEY === DUMMY_KEY)) die(EXIT.integrity, "ingest needs the provider key in the process environment");
  const { ledger, guarded, textChars } = await openLedgerOrDie({ arm: `ingest-${meta.arm_store}`, store_key: meta.store_key, phase: process.env.LME_PHASE ?? null });
  if (!fixture && !ledger) die(EXIT.integrity, "ingest needs a ledger (LME_LEDGER)");
  const calls = [];
  globalThis.fetch = providerFetch({ fixture, ledger, guarded, textChars, calls, allow: ["embed", "embed_batch"] });

  const dbPath = path.join(store, "nox.db");
  // --resume: the ingest process ended after the package's ingest and before the snapshot (the identity crash of
  // the first smoke run). The provider work is in nox.db; every check below runs again on it, nothing is re-sent.
  const resume = flag("resume");
  if (fs.existsSync(path.join(store, "snapshot.db"))) die(EXIT.integrity, `store already ingested: ${store}`);
  if (resume && !fs.existsSync(dbPath)) die(EXIT.integrity, `--resume without an ingested nox.db: ${store}`);
  if (!resume && fs.existsSync(dbPath)) die(EXIT.integrity, `store already ingested: ${store}`);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");
  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const t0 = Date.now();
  const { getDb, closeDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { ingestFile, chunkMarkdown } = await imp("ingest.js");
  const { redact } = await imp("privacy/filter.js");
  const { vectorize } = await imp("vectorize.js");
  const src = fs.readFileSync(path.join(pkg, "dist", "ingest.js"), "utf8");
  const m = src.match(/function sanitizeUtf8\(text\) \{[\s\S]*?\n\}\n/);
  if (!m) die(EXIT.integrity, "sanitizeUtf8 not found in the package");
  const sanitize = new Function(`${m[0]}; return sanitizeUtf8;`)(); // eslint-disable-line no-new-func
  const db = getDb();

  const perFile = {};
  for (const key of meta.order) {
    const file = path.join(store, "ws", "corpus", `${key}.md`);
    const raw = fs.readFileSync(file, "utf8");
    const san = sanitize(raw);
    const red = redact(san);
    const r = resume ? null : await ingestFile(file);
    perFile[key] = { expected: chunkMarkdown(red.text), redactions: red.redactionCount, sanitize_changed: san !== raw, inserted: r?.inserted?.length ?? null };
  }
  const ingestMs = Date.now() - t0;
  const callsInline = calls.length;

  const hasVec = () => tableExists(db, "vec_chunk_map") && tableExists(db, "vec_chunks");
  const missing = () => (hasVec()
    ? db.prepare("SELECT count(*) AS n FROM chunks c WHERE NOT EXISTS (SELECT 1 FROM vec_chunk_map m WHERE m.chunk_id = c.id)").get().n
    : db.prepare("SELECT count(*) AS n FROM chunks").get().n);
  const missingAfterInline = missing();
  let vectorizeResult = null;
  const t1 = Date.now();
  if (missingAfterInline > 0) vectorizeResult = await vectorize({});
  const vectorizeMs = Date.now() - t1;

  const errors = [];
  const g3 = [];
  const getVec = hasVec() ? db.prepare("SELECT v.embedding AS e FROM vec_chunk_map m JOIN vec_chunks v ON v.rowid = m.vec_rowid WHERE m.chunk_id = ?") : null;
  const mapCount = hasVec() ? db.prepare("SELECT chunk_id, count(*) AS n FROM vec_chunk_map GROUP BY chunk_id HAVING n > 1").all() : [];
  if (mapCount.length) errors.push(`vectors: ${mapCount.length} chunks with more than one vector`);
  const chunksPerFile = {};
  const seen = new Set();
  for (const key of meta.order) {
    const rows = db.prepare("SELECT id, chunk_text FROM chunks WHERE source_file = ? ORDER BY id").all(`corpus/${key}.md`);
    seen.add(`corpus/${key}.md`);
    chunksPerFile[key] = rows.length;
    const exp = perFile[key].expected;
    perFile[key].expected_chunks = exp.length;
    perFile[key].expected_sha256 = sha256(JSON.stringify(exp));
    if (JSON.stringify(exp) !== JSON.stringify(rows.map((r) => r.chunk_text))) g3.push(`${key}: persisted chunk texts differ from the prepared content (expected ${exp.length}, stored ${rows.length})`);
    if (rows.length > 20) perFile[key].over_inline_cap = true;
    for (const r of rows) {
      const v = getVec ? getVec.get(r.id) : null;
      if (!v) { g3.push(`${key}: chunk ${r.id} has no vector`); continue; }
      const f = new Float32Array(v.e.buffer, v.e.byteOffset, v.e.byteLength / 4);
      if (f.length !== dim || !f.every(Number.isFinite)) g3.push(`${key}: chunk ${r.id} vector dim ${f.length} or non-finite`);
    }
    delete perFile[key].expected;
  }
  const stray = db.prepare("SELECT DISTINCT source_file FROM chunks").all().map((r) => r.source_file).filter((s) => !seen.has(s));
  if (stray.length) errors.push(`chunks from files outside this store: ${stray.length}`);
  const total = db.prepare("SELECT count(*) AS n FROM chunks").get().n;

  db.pragma("wal_checkpoint(TRUNCATE)");
  const ident = identity(db);
  await db.backup(path.join(store, "snapshot.db"));
  closeDb();
  for (const ext of ["", "-wal", "-shm"]) fs.rmSync(dbPath + ext, { force: true });
  const report = {
    store_key: meta.store_key, arm_store: meta.arm_store, package_version: pkgVersion, package_inventory: inventory(pkg),
    fixture, resumed: resume, dim, chunks: total, files: meta.order.length, chunks_per_file: chunksPerFile, per_file: perFile, identity: ident,
    snapshot_sha256: sha256(fs.readFileSync(path.join(store, "snapshot.db"))),
    snapshot_bytes: fs.statSync(path.join(store, "snapshot.db")).size,
    inline: { missing_after_inline: missingAfterInline, calls: callsInline },
    vectorize: vectorizeResult, missing_after_vectorize: g3.filter((x) => x.includes("no vector")).length,
    measure: { ingest_ms: ingestMs, vectorize_ms: vectorizeMs, ...measure(calls),
      tasks: [...new Set(calls.map((c) => c.task))], url_paths: [...new Set(calls.map((c) => c.url_path))] },
    errors, g3,
  };
  if (calls.some((c) => c.task !== "RETRIEVAL_DOCUMENT")) errors.push("an ingest embedding that is not RETRIEVAL_DOCUMENT");
  fs.writeFileSync(path.join(store, "ingest-report.json"), JSON.stringify(report, null, 1));
  if (errors.length) die(EXIT.integrity, errors.join("; "));
  if (g3.length) die(EXIT.integrity, `ingest integrity: ${g3.slice(0, 5).join("; ")}${g3.length > 5 ? ` (+${g3.length - 5})` : ""}`);
  console.log(JSON.stringify({ store_key: meta.store_key, chunks: total, files: meta.order.length, ok: true }));
}

// ======================================================================================================
async function embedQuery() {
  const fixture = flag("fixture");
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  checkPackage(pkg);
  envAllow(fixture ? { NOX_EMBEDDING_DIM: String(FIXTURE_DIM) } : {});
  if (!fixture && (!process.env.GEMINI_API_KEY || process.env.GEMINI_API_KEY === DUMMY_KEY)) die(EXIT.integrity, "embed-query needs the provider key");
  const queries = JSON.parse(fs.readFileSync(path.resolve(arg("queries")), "utf8"));
  const out = path.resolve(arg("out") ?? die(EXIT.integrity, "--out required"));
  const { ledger, guarded, textChars } = await openLedgerOrDie({ arm: "query-embed", phase: process.env.LME_PHASE ?? null });
  if (!fixture && !ledger) die(EXIT.integrity, "embed-query needs a ledger (LME_LEDGER)");
  const calls = [];
  const inner = providerFetch({ fixture, ledger, guarded, textChars, calls, allow: ["embed"] });
  let last = null;
  globalThis.fetch = async (url, init) => {
    last = { body: init.body, url_path: new URL(String(url)).pathname };
    return inner(url, init);
  };
  const { embedText } = await import(pathToFileURL(path.join(pkg, "dist", "embed.js")).href);
  const res = [];
  const t0 = Date.now();
  for (const q of queries) {
    last = null;
    const n0 = calls.length;
    let vec = null;
    let error = null;
    try {
      vec = Array.from(await embedText(q.query.trim()));
    } catch (e) {
      error = String(e?.message ?? e);
    }
    const dim = fixture ? FIXTURE_DIM : DIM;
    const ok = !!vec && vec.length === dim && vec.every(Number.isFinite) && last && JSON.parse(last.body).taskType === "RETRIEVAL_QUERY";
    res.push({
      qkey: q.qkey, ok, error, calls: calls.length - n0,
      request_body: last?.body ?? null, request_body_sha256: last ? sha256(last.body) : null,
      endpoint: last?.url_path ?? null, model: last ? JSON.parse(last.body).model : null, dim: vec?.length ?? null,
      vector: ok ? vec : null, vector_sha256: ok ? vectorSha(vec) : null,
    });
  }
  fs.writeFileSync(out, JSON.stringify({ package_version: PKG_VERSION, fixture, measure: { ms: Date.now() - t0, ...measure(calls) }, queries: res }));
  const bad = res.filter((r) => !r.ok).length;
  console.log(JSON.stringify({ queries: res.length, failed: bad }));
  process.exit(bad ? EXIT.technical : EXIT.ok);
}

// --- leg states from a trace (as stage D) -------------------------------------------------------------
export function ftsLegState(t) {
  if (!t) return "not_run";
  if (t.states.includes("sql_error")) return "sql_error";
  if (t.states.includes("fallback")) return "fallback";
  if (t.states.includes("ran")) return "ran";
  if (t.states.includes("zero_matches")) return "zero_matches";
  return "not_run";
}
export function denseLegState(t) {
  if (!t) return "not_run";
  if (t.states.includes("fallback")) return "fallback";
  if (t.states.includes("ran")) return "ran";
  if (t.states.includes("zero_matches")) return "zero_matches";
  return "not_run";
}
export const legValid = (leg, state) => state === "ran" || (leg === "fts" && state === "zero_matches");

async function search() {
  const armName = arg("arm");
  const spec = ARMS[armName] ?? die(EXIT.integrity, `unknown arm ${armName}`);
  const fixture = flag("fixture");
  if (spec.fixtureOnly && !fixture) die(EXIT.integrity, `${armName} is a fixture-only arm`);
  const traceOn = !flag("notrace");
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  const att = path.resolve(arg("out") ?? die(EXIT.integrity, "--out required"));
  const pkgVersion = checkPackage(pkg);
  const meta = JSON.parse(fs.readFileSync(path.join(store, "store.json"), "utf8"));
  if (spec.store !== "*" && meta.arm_store !== spec.store) die(EXIT.integrity, `${armName} runs on store ${spec.store}, got ${meta.arm_store}`);
  const q = JSON.parse(fs.readFileSync(path.resolve(arg("query") ?? die(EXIT.integrity, "--query required")), "utf8"));
  const rec = JSON.parse(fs.readFileSync(path.resolve(arg("vector") ?? die(EXIT.integrity, "--vector required")), "utf8"));
  if (rec.qkey !== q.qkey) die(EXIT.integrity, "vector record and query differ in key");

  const tracePath = path.join(att, "trace.jsonl");
  const want = { ...spec.env };
  if (traceOn) want.NOX_SEARCH_TRACE = tracePath;
  if (fixture) want.NOX_EMBEDDING_DIM = String(FIXTURE_DIM);
  const got = envAllow(want);
  if (process.env.GEMINI_API_KEY !== DUMMY_KEY) die(EXIT.integrity, "GEMINI_API_KEY must be the offline dummy in a search");
  for (const k of Object.keys(process.env)) if (/API_KEY|TOKEN|SECRET/i.test(k) && k !== "GEMINI_API_KEY") die(EXIT.integrity, `credential-like variable set: ${k}`);
  const dim = fixture ? FIXTURE_DIM : DIM;
  if (!Array.isArray(rec.vector) || rec.vector.length !== dim || !rec.vector.every(Number.isFinite)) die(EXIT.integrity, "vectors: recorded query vector missing, not finite or of the wrong dimension");
  if (vectorSha(rec.vector) !== rec.vector_sha256) die(EXIT.integrity, "vectors: recorded vector sha256 differs");

  if (fs.existsSync(att) && fs.readdirSync(att).length) die(EXIT.integrity, `attempt dir not empty: ${att}`);
  fs.mkdirSync(att, { recursive: true });
  for (const ext of ["-wal", "-shm", "-journal"]) if (fs.existsSync(path.join(store, "snapshot.db" + ext))) die(EXIT.integrity, `store identity: snapshot has a ${ext} file beside it`);
  const ingestReport = JSON.parse(fs.readFileSync(path.join(store, "ingest-report.json"), "utf8"));
  const snapBytes = fs.readFileSync(path.join(store, "snapshot.db"));
  if (sha256(snapBytes) !== ingestReport.snapshot_sha256) die(EXIT.integrity, "store identity: snapshot sha256 differs from the ingest report");
  const dbPath = path.join(att, "nox.db");
  fs.writeFileSync(dbPath, snapBytes);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");

  // offline interceptor: no real fetch exists in this process
  const calls = [];
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    const body = typeof init?.body === "string" ? init.body : null;
    const c = { url_path: (() => { try { return new URL(u).pathname; } catch { return "?"; } })(), body_sha256: body ? sha256(body) : null };
    calls.push(c);
    if (!(c.url_path.endsWith(":embedContent") && body === rec.request_body)) {
      c.unexpected = true;
      throw new Error("offline interceptor: request differs from the recorded query embedding");
    }
    return new Response(JSON.stringify({ embedding: { values: rec.vector } }), { status: 200, headers: { "Content-Type": "application/json" } });
  };
  const warnings = [];
  const realErr = console.error;
  console.error = (...a) => { warnings.push(a.map(String).join(" ")); realErr(...a); };

  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const { getDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { searchHybrid } = await imp("search.js");
  const db = getDb();
  const before = identity(db);
  if (JSON.stringify(before) !== JSON.stringify(ingestReport.identity)) die(EXIT.integrity, "store identity: logical identity at open differs from ingest");

  const legRuns = [];
  const realPrepare = db.prepare.bind(db);
  db.prepare = (sql) => {
    const stmt = realPrepare(sql);
    const isFts = /FROM\s+chunks_fts[\s\S]*MATCH/i.test(sql);
    const leg = isFts ? "fts" : /vec_chunks[\s\S]*MATCH|MATCH[\s\S]*vec_chunks/i.test(sql) ? "knn" : null;
    if (!leg) return stmt;
    const realAll = stmt.all.bind(stmt);
    stmt.all = (...p) => {
      const via = leg === "fts" && /searchSemantic/.test(new Error().stack ?? "") ? "dense_fallback" : leg;
      const r = { leg: via };
      legRuns.push(r);
      try {
        const rows = realAll(...p);
        r.rows = rows.length;
        return rows;
      } catch (e) {
        r.error = e.message;
        throw e;
      }
    };
    return stmt;
  };

  const t0 = process.hrtime.bigint();
  let results = null;
  let searchError = null;
  try {
    results = await searchHybrid(q.query, LIMIT, false, undefined, { surface: "eval" });
  } catch (e) {
    searchError = String(e?.message ?? e);
  }
  const searchMs = Number(process.hrtime.bigint() - t0) / 1e6;
  db.prepare = realPrepare;
  console.error = realErr;
  const after = identity(db);
  if (JSON.stringify(before) !== JSON.stringify(after)) die(EXIT.integrity, "store identity: changed by the search");

  let trace = null;
  if (traceOn) {
    const lines = fs.existsSync(tracePath) ? fs.readFileSync(tracePath, "utf8").split("\n").filter(Boolean) : [];
    if (lines.length !== 1 && !searchError) die(EXIT.integrity, `trace: expected one line, found ${lines.length}`);
    trace = lines.length ? JSON.parse(lines[0]) : null;
  }
  const ftsRuns = legRuns.filter((r) => r.leg === "fts");
  const knnRuns = legRuns.filter((r) => r.leg === "knn");
  const denseFailedSql = legRuns.some((r) => r.leg === "dense_fallback") || warnings.some((w) => w.includes("Semantic search failed") || w.includes("Vector index empty"));
  let legs;
  if (trace) legs = { fts: ftsLegState(trace.fts?.[0]), dense: denseLegState(trace.dense), fts_batches: trace.fts?.length ?? 0 };
  else {
    const sqlState = (runs) => (runs.length === 0 ? "not_run" : runs.some((r) => r.error) ? "sql_error" : runs.some((r) => r.rows > 0) ? "ran" : "zero_matches");
    legs = { fts: sqlState(ftsRuns), dense: denseFailedSql ? "fallback" : sqlState(knnRuns), fts_batches: ftsRuns.length };
  }
  const legDisagree = [];
  if (trace) {
    if (denseFailedSql !== (legs.dense === "fallback")) legDisagree.push(`dense: trace ${legs.dense}, sql fallback ${denseFailedSql}`);
    if (ftsRuns.some((r) => r.error) !== (legs.fts === "sql_error")) legDisagree.push(`fts: trace ${legs.fts}, sql error ${ftsRuns.some((r) => r.error)}`);
  }
  const vecErrors = [];
  if (calls.length !== 1) vecErrors.push(`${calls.length} provider requests, expected 1`);
  if (calls.some((c) => c.unexpected)) vecErrors.push("a provider request differs from the recorded one");
  const technical = !!searchError || !legValid("fts", legs.fts) || !legValid("dense", legs.dense) || legs.fts_batches !== 1 || legDisagree.length > 0 || vecErrors.length > 0;

  // returned units: chunk ids, their persisted text (renderer input) and the G5 chain unit -> file
  const integrity = [];
  const byId = realPrepare("SELECT source_file, chunk_text FROM chunks WHERE id = ?");
  const files = new Set(meta.order.map((k) => `corpus/${k}.md`));
  const units = (results && !technical ? results : []).map((r, i) => {
    const row = byId.get(r.id);
    if (!row) integrity.push(`unit ${r.id}: no such chunk`);
    else {
      if (!files.has(row.source_file)) integrity.push(`unit ${r.id}: file ${row.source_file} not in the store`);
      if (row.chunk_text !== r.chunk_text) integrity.push(`unit ${r.id}: returned chunk_text differs from the persisted one`);
    }
    return { rank: i + 1, id: r.id, source_file: row?.source_file ?? null, chunk_text: r.chunk_text, chunk_sha256: sha256(r.chunk_text ?? ""), score: r.score, match_type: r.match_type ?? null };
  });
  if (new Set(units.map((u) => u.id)).size !== units.length) integrity.push("a unit repeated");

  const out = {
    arm: armName, store_key: meta.store_key, qkey: q.qkey, package_version: pkgVersion, trace_on: traceOn, fixture,
    env: Object.fromEntries(Object.entries(got).map(([k, v]) => [k, k === "NOX_SEARCH_TRACE" ? "<attempt>/trace.jsonl" : v])),
    limit: LIMIT, returned: units.length, search_ms: searchMs, state: technical ? "technical_failure" : "valid",
    search_error: searchError, legs, leg_disagreement: legDisagree, vector_errors: vecErrors, warnings,
    vector_sha256: rec.vector_sha256, request_body_sha256: rec.request_body_sha256, units, integrity,
    identity_unchanged: true, trace_summary: trace ? { k: trace.switches?.rrf?.k, wFts: trace.switches?.rrf?.wFts, wSem: trace.switches?.rrf?.wSem,
      final: trace.final, fusion_keys: (trace.fusion?.keys ?? []).map((x) => ({ key: x.key.startsWith("id::") ? "id" : "prefix", representativeId: x.representativeId, mergedIds: x.mergedIds, fused: x.fused, contributions: x.contributions })) } : null,
  };
  fs.writeFileSync(path.join(att, "result.json"), JSON.stringify(out, null, 1));
  if (integrity.length) die(EXIT.integrity, `G5: ${integrity.slice(0, 3).join("; ")}`);
  console.log(JSON.stringify({ arm: armName, qkey: q.qkey, state: out.state, returned: units.length }));
  process.exit(technical ? EXIT.technical : EXIT.ok);
}

// reidentify: recompute the logical identity of an ingested store (format 2) from its snapshot.db, opened the
// way a search opens it (a disposable copy, the package's getDb), after checking the snapshot sha256 against the
// ingest report. The previous identity is kept as identity_previous.
async function reidentify() {
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  checkPackage(pkg);
  const repPath = path.join(store, "ingest-report.json");
  const rep = JSON.parse(fs.readFileSync(repPath, "utf8"));
  if (rep.identity?.format === IDENTITY_FORMAT) { console.log(JSON.stringify({ store_key: rep.store_key, already: true })); return; }
  for (const ext of ["-wal", "-shm", "-journal"]) if (fs.existsSync(path.join(store, "snapshot.db" + ext))) die(EXIT.integrity, `snapshot has a ${ext} file beside it`);
  const snap = fs.readFileSync(path.join(store, "snapshot.db"));
  if (sha256(snap) !== rep.snapshot_sha256) die(EXIT.integrity, "snapshot sha256 differs from the ingest report");
  const tmp = fs.mkdtempSync(path.join(store, "reid-"));
  const dbPath = path.join(tmp, "nox.db");
  fs.writeFileSync(dbPath, snap);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");
  globalThis.fetch = async () => { throw new Error("reidentify makes no provider call"); };
  const { getDb, closeDb, DB_PATH } = await import(pathToFileURL(path.join(pkg, "dist", "db.js")).href);
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const ident = identity(getDb());
  closeDb();
  fs.rmSync(tmp, { recursive: true, force: true });
  if (sha256(fs.readFileSync(path.join(store, "snapshot.db"))) !== rep.snapshot_sha256) die(EXIT.integrity, "snapshot changed during reidentify");
  rep.identity_previous = rep.identity;
  rep.identity = ident;
  rep.identity_recomputed = { from: "snapshot.db (sha256 checked against snapshot_sha256)", format: IDENTITY_FORMAT };
  fs.writeFileSync(repPath, JSON.stringify(rep, null, 1));
  console.log(JSON.stringify({ store_key: rep.store_key, reidentified: true }));
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  if (mode === "ingest") await ingest();
  else if (mode === "embed-query") await embedQuery();
  else if (mode === "search") await search();
  else if (mode === "reidentify") await reidentify();
  else die(EXIT.integrity, `unknown mode ${mode}`);
}
