#!/usr/bin/env node
// nox-mem driver of the LongMemEval_S study (PROTOCOL.md §3 N-3.11.3 / N-3.11.2, gates G1, G3, G5,
// G6, G8). One process per question and per attempt; the package's getDb() is a per-process
// singleton, so NOX_DB_PATH and OPENCLAW_WORKSPACE are set before the package is imported.
//
//   ingest --pkg <node_modules/nox-mem> --store <DIR>
//       DIR was written by prepare_store.py (question.json + ws/corpus/<key>.md). Ingests every file
//       in question.json order with the package's ingestFile(), checks G1 and G3, checkpoints the
//       WAL and writes DIR/snapshot.db with the SQLite backup API, then DIR/ingest-report.json.
//       Exit 0 = pass; 3 = G3 shortfall (the orchestrator rebuilds the store once); 2 = integrity
//       violation (abort the run).
//   search --pkg <node_modules/nox-mem> --store <DIR> --attempt <ATT_DIR> --arm N-3.11.3|N-3.11.2 [--query Q]
//       Copies DIR/snapshot.db into ATT_DIR, opens it with the given package, checks that its logical
//       identity equals the one recorded at ingest (G6), runs ONE searchHybrid(query, n_units, false,
//       undefined, {surface: "eval"}) with every leg instrumented (G8 C), checks the identity again,
//       reads each unit's session from the store's own source_file (G5), and writes ATT_DIR/result.json.
//       Exit 0 = attempt valid; 4 = technical failure (orchestrator retries); 2 = integrity violation.
//
// G9: every provider call first reserves an upper bound in the ledger named by LME_LEDGER
// (ledger.mjs); a refusal ends the process with exit 2.
//
// Nothing here receives gold, session ids or question ids: only the store key, the query and the
// opaque session keys of question.json.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { pathToFileURL } from "node:url";
import { LedgerRefusal, openLedger } from "./ledger.mjs";

const EXIT = { ok: 0, integrity: 2, g3: 3, technical: 4 };
const ALLOWED_SET = new Set(["NOX_DB_PATH", "NOX_TOP_K_EXPAND", "NOX_EVAL_MODE", "NOX_HYBRID_DB_PATH"]);
// Every other NOX_* must be unset (PROTOCOL.md §3, environment allow-list).
const DIM = 3072;

const argv = process.argv.slice(2);
const mode = argv[0];
const arg = (name, dflt) => {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] : dflt;
};
const die = (code, msg) => {
  console.error(`[noxmem_arm] ${msg}`);
  process.exit(code);
};
const sha256 = (x) => crypto.createHash("sha256").update(x).digest("hex");

// --- environment allow-list (before anything else) -------------------------------------------------
for (const k of Object.keys(process.env)) {
  if (k.startsWith("NOX_") && !ALLOWED_SET.has(k)) die(EXIT.integrity, `forbidden environment variable set: ${k}`);
}

const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
const ws = path.join(store, "ws");
const question = JSON.parse(fs.readFileSync(path.join(store, "question.json"), "utf8"));
const keys = new Set(question.order);
const pkgVersion = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);

function inventory(dir) {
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

const envRecord = () =>
  Object.fromEntries(
    ["NOX_DB_PATH", "OPENCLAW_WORKSPACE", "NOX_TOP_K_EXPAND", "NOX_EVAL_MODE", "NOX_HYBRID_DB_PATH"].map((k) => [k, process.env[k] ?? null]),
  );

// --- spending cap (G9): ledger.mjs, same format as ledger.py ---------------------------------------
// The package would swallow an exception thrown from inside its fetch, so a refusal ends the process.
let ledger = null;
try {
  ledger = openLedger(process.env.LME_LEDGER || null, {
    arm: process.env.LME_ARM ?? null, store_key: process.env.LME_STORE_KEY ?? null, phase: process.env.LME_PHASE ?? null,
  });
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

// --- network instrumentation: every provider call is recorded --------------------------------------
const calls = [];
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => {
  const u = String(url);
  const kind = u.includes(":batchEmbedContents") ? "embed_batch" : u.includes(":embedContent") ? "embed" : u.includes(":generateContent") ? "generate" : "other";
  const billable = kind !== "other";
  if (!billable && ledger && new URL(u).hostname === "generativelanguage.googleapis.com") {
    die(EXIT.integrity, `G9: unrecognised provider call ${new URL(u).pathname}`);
  }
  if (billable && init?.body != null && typeof init.body !== "string") die(EXIT.integrity, "G9: provider call with a body that cannot be sized");
  const body = typeof init?.body === "string" ? init.body : "";
  const rec = { kind, t0: Date.now(), req_chars: body.length, status: null, error: null };
  calls.push(rec);
  const reservation = billable && ledger ? guarded(() => ledger.reserve(kind, body)) : null;
  if (reservation) rec.reservation = reservation;
  try {
    const resp = await realFetch(url, init);
    rec.status = resp.status;
    rec.ms = Date.now() - rec.t0;
    if (kind === "generate" && reservation && resp.ok) {
      try {
        const um = (await resp.clone().json())?.usageMetadata ?? null;
        if (um) {
          guarded(() => ledger.reconcile(reservation, um));
          rec.usage = um;
        }
      } catch (e) {
        rec.usage_error = String(e?.message ?? e);
      }
    }
    if (kind === "embed" && body.includes("RETRIEVAL_QUERY") && resp.ok) {
      try {
        const j = await resp.clone().json();
        rec.query_vector = j?.embedding?.values ?? null;
      } catch (e) {
        rec.error = `query vector unreadable: ${e.message}`;
      }
    }
    return resp;
  } catch (e) {
    rec.error = String(e?.message ?? e);
    rec.ms = Date.now() - rec.t0;
    throw e;
  }
};

// --- logical identity of a store (G6) --------------------------------------------------------------
function tableExists(db, name) {
  return !!db.prepare("SELECT 1 FROM sqlite_master WHERE name = ?").get(name);
}
function identity(db) {
  const h = (rows) => sha256(JSON.stringify(rows, (_, v) => (Buffer.isBuffer(v) ? sha256(v) : typeof v === "bigint" ? v.toString() : v)));
  const id = {
    chunks: h(db.prepare("SELECT * FROM chunks ORDER BY id").all()),
    fts_content: h(db.prepare("SELECT rowid, chunk_text, source_file, chunk_type FROM chunks_fts ORDER BY rowid").all()),
    // An absent table and an empty one have the same content: both hash as [].
    meta: h(tableExists(db, "meta") ? db.prepare("SELECT * FROM meta ORDER BY key").all() : []),
    vec_map: h(tableExists(db, "vec_chunk_map") ? db.prepare("SELECT * FROM vec_chunk_map ORDER BY vec_rowid").all() : []),
    vec_values: h(tableExists(db, "vec_chunks") ? db.prepare("SELECT rowid, embedding FROM vec_chunks ORDER BY rowid").all() : []),
  };
  try {
    db.prepare("INSERT INTO chunks_fts(chunks_fts) VALUES('integrity-check')").run();
    id.fts_integrity = "ok";
  } catch (e) {
    id.fts_integrity = `error: ${e.message}`;
  }
  return id;
}
const sameIdentity = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// --- package text preparation, for G3 ------------------------------------------------------------
function packageSanitizer() {
  // sanitizeUtf8 is not exported: take its source from the installed dist/ingest.js, record its sha256.
  const src = fs.readFileSync(path.join(pkg, "dist", "ingest.js"), "utf8");
  const m = src.match(/function sanitizeUtf8\(text\) \{[\s\S]*?\n\}\n/);
  if (!m) die(EXIT.integrity, "sanitizeUtf8 not found in the package");
  const body = m[0];
  // eslint-disable-next-line no-new-func
  const fn = new Function(`${body}; return sanitizeUtf8;`)();
  return { fn, sha256: sha256(body) };
}
const norm = (s) => s.replace(/\s+/g, " ").trim();

async function ingest() {
  const dbPath = path.join(store, "nox.db");
  if (fs.existsSync(dbPath) || fs.existsSync(path.join(store, "snapshot.db"))) die(EXIT.integrity, `store already ingested: ${store}`);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = ws;
  const t0 = Date.now();
  const { getDb, closeDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { ingestFile, chunkMarkdown } = await imp("ingest.js");
  const { redact } = await imp("privacy/filter.js");
  const san = packageSanitizer();
  const db = getDb();

  const perFile = {};
  for (const key of question.order) {
    const file = path.join(ws, "corpus", `${key}.md`);
    const r = await ingestFile(file);
    const raw = fs.readFileSync(file, "utf8");
    const sanitized = san.fn(raw);
    const red = redact(sanitized);
    perFile[key] = {
      expected: chunkMarkdown(red.text),
      repaired: sanitized !== raw,
      redactions: red.redactionCount,
      inserted: r?.inserted?.length ?? null,
    };
  }

  // G1: neutral paths give chunk_type 'other' and source_date NULL for every chunk.
  const g1 = db.prepare("SELECT count(*) AS n, sum(source_date IS NULL) AS null_date, sum(chunk_type = 'other') AS other FROM chunks").get();
  const errors = [];
  if (g1.n === 0 || g1.null_date !== g1.n || g1.other !== g1.n) errors.push(`G1: chunks ${g1.n}, source_date NULL ${g1.null_date}, type other ${g1.other}`);

  // G3: chunks of each file, in order, equal the package's own preparation; one finite 3,072-d vector each.
  const g3 = [];
  const hasVec = tableExists(db, "vec_chunk_map") && tableExists(db, "vec_chunks");
  const getVec = hasVec ? db.prepare("SELECT v.embedding AS e FROM vec_chunk_map m JOIN vec_chunks v ON v.rowid = m.vec_rowid WHERE m.chunk_id = ?") : null;
  const seenFiles = new Set();
  for (const key of question.order) {
    const rows = db.prepare("SELECT id, chunk_text FROM chunks WHERE source_file = ? ORDER BY id").all(`corpus/${key}.md`);
    seenFiles.add(`corpus/${key}.md`);
    const exp = perFile[key].expected.map((c) => norm(typeof c === "string" ? c : c.text ?? c.chunk_text ?? ""));
    const got = rows.map((r) => norm(r.chunk_text));
    if (JSON.stringify(exp) !== JSON.stringify(got)) g3.push(`${key}: chunk texts differ (expected ${exp.length}, stored ${got.length})`);
    for (const r of rows) {
      const v = getVec ? getVec.get(r.id) : null;
      if (!v) {
        g3.push(`${key}: chunk ${r.id} has no vector`);
        continue;
      }
      const f = new Float32Array(v.e.buffer, v.e.byteOffset, v.e.byteLength / 4);
      if (f.length !== DIM || !f.every(Number.isFinite)) g3.push(`${key}: chunk ${r.id} vector dim ${f.length} or non-finite`);
    }
    delete perFile[key].expected;
  }
  const stray = db.prepare("SELECT DISTINCT source_file FROM chunks").all().map((r) => r.source_file).filter((s) => !seenFiles.has(s));
  if (stray.length) errors.push(`G4: chunks from files outside this question: ${stray.slice(0, 5).join(", ")}`);

  db.pragma("wal_checkpoint(TRUNCATE)");
  const ident = identity(db);
  await db.backup(path.join(store, "snapshot.db"));
  closeDb();

  const report = {
    store_key: question.store_key, package_version: pkgVersion, package_inventory: inventory(pkg),
    sanitize_src_sha256: san.sha256, env: envRecord(), chunks: g1.n,
    files: question.order.length, per_file: perFile, identity: ident,
    provider_calls: calls.map(({ query_vector, ...c }) => c),
    embed_request_chars: calls.filter((c) => c.kind.startsWith("embed")).reduce((a, c) => a + c.req_chars, 0),
    errors, g3, duration_ms: Date.now() - t0,
  };
  fs.writeFileSync(path.join(store, "ingest-report.json"), JSON.stringify(report, null, 1));
  if (errors.length) die(EXIT.integrity, errors.join("; "));
  if (g3.length) die(EXIT.g3, `G3 shortfall: ${g3.slice(0, 5).join("; ")}${g3.length > 5 ? ` (+${g3.length - 5})` : ""}`);
  console.log(JSON.stringify({ store_key: question.store_key, chunks: g1.n, ok: true }));
}

async function search() {
  const arm = arg("arm");
  if (!["N-3.11.3", "N-3.11.2"].includes(arm)) die(EXIT.integrity, `--arm must be N-3.11.3 or N-3.11.2, got ${arm}`);
  const att = path.resolve(arg("attempt") ?? die(EXIT.integrity, "--attempt required"));
  if (fs.existsSync(att) && fs.readdirSync(att).length) die(EXIT.integrity, `attempt dir not empty: ${att}`);
  fs.mkdirSync(att, { recursive: true });
  const ingestReport = JSON.parse(fs.readFileSync(path.join(store, "ingest-report.json"), "utf8"));
  const dbPath = path.join(att, "nox.db");
  // A snapshot is one closed file: a -wal or -shm beside it means a writer touched it after the
  // backup, and copying the main file alone would silently miss that state (G6).
  for (const ext of ["-wal", "-shm", "-journal"]) {
    if (fs.existsSync(path.join(store, "snapshot.db" + ext))) die(EXIT.integrity, `G6: snapshot has a ${ext} file beside it`);
  }
  fs.copyFileSync(path.join(store, "snapshot.db"), dbPath);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = ws;

  // Dense-leg fallback is only visible on stderr: "[WARN] Semantic search failed, falling back to FTS".
  const warnings = [];
  const realErr = console.error;
  console.error = (...a) => {
    warnings.push(a.map(String).join(" "));
    realErr(...a);
  };

  const { getDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { searchHybrid } = await imp("search.js");
  const db = getDb();

  const before = identity(db);
  if (!sameIdentity(before, ingestReport.identity)) die(EXIT.integrity, `G6: store identity at open differs from ingest: ${JSON.stringify(before)} vs ${JSON.stringify(ingestReport.identity)}`);
  const nUnits = db.prepare("SELECT count(*) AS n FROM chunks").get().n;

  // Leg instrumentation where the SQL runs: wrap statements on chunks_fts and on vec_chunks.
  const legRuns = [];
  const realPrepare = db.prepare.bind(db);
  db.prepare = (sql) => {
    const stmt = realPrepare(sql);
    const leg = /FROM\s+chunks_fts[\s\S]*MATCH/i.test(sql) ? "fts" : /vec_chunks[\s\S]*MATCH|MATCH[\s\S]*vec_chunks/i.test(sql) ? "knn" : null;
    if (!leg) return stmt;
    const realAll = stmt.all.bind(stmt);
    stmt.all = (...p) => {
      // FTS run from inside searchSemantic is the dense leg falling back to FTS, not a lexical leg.
      const via = leg === "fts" && /searchSemantic/.test(new Error().stack ?? "") ? "dense_fallback" : leg;
      const r = { leg: via, param: typeof p[0] === "string" ? p[0] : null };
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

  const queryText = arg("query") ?? question.query;
  const wall = new Date().toISOString();
  let results;
  let searchError = null;
  try {
    results = await searchHybrid(queryText, nUnits, false, undefined, { surface: "eval" });
  } catch (e) {
    searchError = String(e?.message ?? e);
  }
  db.prepare = realPrepare;
  console.error = realErr;

  const after = identity(db);
  if (!sameIdentity(before, after)) die(EXIT.integrity, `G6: ranking state changed by the search: ${Object.keys(before).filter((k) => before[k] !== after[k]).join(", ")}`);

  // Leg states (G8 C).
  const fts = legRuns.filter((r) => r.leg === "fts");
  const knn = legRuns.filter((r) => r.leg === "knn");
  const legState = (runs) => (runs.length === 0 ? "not_run" : runs.some((r) => r.error) ? "error" : runs.some((r) => r.rows > 0) ? "ok" : "zero_matches");
  const queryEmbeds = calls.filter((c) => c.kind === "embed");
  // The original query's FTS runs first (synchronously, inside searchHybrid); variants follow after
  // expansion resolves. This split assumes one FTS run per search() call, which holds with an embedding
  // key present (the AND->OR fallback is then off in 3.11.2, and 3.11.3 queries OR directly).
  const denseFailed = legRuns.some((r) => r.leg === "dense_fallback") ||
    warnings.some((w) => w.includes("Semantic search failed") || w.includes("Vector index empty")) ||
    queryEmbeds.some((c) => c.error || (c.status !== null && c.status >= 400));
  const generate = calls.filter((c) => c.kind === "generate");
  // Without an expansion provider call there are no variants: every lexical run belongs to the
  // original query (including 3.11.2's AND->OR fallback, active only without an embedding key).
  const nOrig = generate.length === 0 ? fts.length : 1;
  const legs = {
    fts_original: legState(fts.slice(0, nOrig)),
    fts_variants: fts.length > nOrig ? legState(fts.slice(nOrig)) : "not_run",
    dense: denseFailed ? "error" : legState(knn),
  };
  const expansion = { provider_calls: generate.length, failed: generate.filter((c) => c.error || c.status >= 400).length, words: queryText.trim().split(/\s+/).length };
  if (arm === "N-3.11.3" && expansion.provider_calls > 0) die(EXIT.integrity, "N-3.11.3 made an expansion provider call");

  // Units, with the session read from the store's own source_file (G5).
  const units = [];
  const integrity = [];
  if (results) {
    const srcOf = db.prepare("SELECT source_file FROM chunks WHERE id = ?");
    const seen = new Set();
    results.forEach((r, i) => {
      const row = srcOf.get(r.id);
      const m = row && /^corpus\/([0-9a-f]{12})\.md$/.exec(row.source_file);
      if (!m || !keys.has(m[1])) integrity.push(`unit ${r.id} has no session of this question (${row?.source_file})`);
      if (seen.has(r.id)) integrity.push(`unit ${r.id} repeated`);
      if (!Number.isFinite(r.score)) integrity.push(`unit ${r.id} non-finite score`);
      seen.add(r.id);
      units.push({ rank: i + 1, unit_id: String(r.id), session_key: m ? m[1] : null, score: r.score, match_type: r.match_type ?? null });
    });
  }
  const qv = queryEmbeds.find((c) => c.query_vector)?.query_vector ?? null;
  const technical = searchError || Object.values(legs).includes("error") || legs.fts_original === "not_run" || legs.dense === "not_run";
  const out = {
    arm, store_key: question.store_key, package_version: pkgVersion, package_inventory: inventory(pkg),
    env: envRecord(), wall_clock: wall, requested_depth: nUnits, returned: units.length,
    state: technical ? "technical_failure" : "valid", search_error: searchError, legs, leg_runs: legRuns,
    expansion, provider_calls: calls.map(({ query_vector, ...c }) => c), query_vector: qv,
    warnings, identity: before, units: technical ? [] : units, integrity,
    // G8 (S) canary: a diagnostic query replaces the question; such a result is never scored.
    canary: queryText === question.query ? null : { query: queryText, fts_original_rows: fts.slice(0, nOrig).reduce((a, r) => a + (r.rows ?? 0), 0) },
  };
  fs.writeFileSync(path.join(att, "result.json"), JSON.stringify(out));
  if (integrity.length) die(EXIT.integrity, `G5: ${integrity.slice(0, 3).join("; ")}`);
  console.log(JSON.stringify({ store_key: question.store_key, arm, state: out.state, returned: units.length, legs }));
  process.exit(technical ? EXIT.technical : EXIT.ok);
}

if (mode === "ingest") await ingest();
else if (mode === "search") await search();
else die(EXIT.integrity, "mode must be ingest or search");
