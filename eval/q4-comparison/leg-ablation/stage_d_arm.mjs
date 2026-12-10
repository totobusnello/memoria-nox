#!/usr/bin/env node
// Stage D driver of the leg-ablation study (PROTOCOL.md §3, §4, §6). Successor of ../lme-s/noxmem_arm.mjs:
// one process per (question, arm); the package's getDb() is a per-process singleton and the boost switches
// are read at module load, so every NOX_* is fixed before the package is imported.
//
//   search --pkg <node_modules/nox-mem> --store <DIR> --out <ATT_DIR> --arm <ARM>
//          --vector-from <historical result.json>  [--snapshot-sha256 HEX] [--expect-request FILE]
//          --n-units N [--fixture] [--inject prepare_throws|all_throws|empty_vec|embed_fail]
//       Copies DIR/snapshot.db into ATT_DIR (after checking its sha256 against the preserved manifest),
//       checks the LME_S G6 logical identity before and after, runs ONE
//       searchHybrid(query, n, false, undefined, {surface: "eval"}) with every provider call answered by an
//       offline interceptor holding the scored attempt's query vector (network is also blocked by the
//       caller), and writes ATT_DIR/result.json (+ trace.jsonl when the arm traces). For A0 it also writes
//       the offline arms (L-sem, L-fts, L-sem-p, L-fts-p, L-raw, A0-recomputed, R-w2, R-k10) to
//       ATT_DIR/offline.json and the real-question opportunity counts.
//       Exit 0 = valid; 4 = technical failure; 2 = integrity violation (G5, G6, vectors, environment).
//
//   ingest-u1 --pkg <node_modules/nox-mem> --store <DIR>
//       DIR was written by u1_store.py (question.json + ws/corpus/<turn key>.md + turn-map.json outside ws).
//       Same as noxmem_arm.mjs ingest (G1, G3, G4, snapshot) with the ledger reserving every provider call.
//
// Nothing here receives gold, session ids or question ids.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { pathToFileURL } from "node:url";
import { recompute } from "./recompute.mjs";

const EXIT = { ok: 0, integrity: 2, g3: 3, technical: 4 };
const DIM = 3072;
const DUMMY_KEY = "offline-replay-no-network";
const NEG_ENV = {
  NOX_DISABLE_TYPE_BOOST: "1", NOX_DISABLE_TIER_BOOST: "1", NOX_DISABLE_SOURCE_TYPE_BOOST: "1",
  NOX_DISABLE_SECTION_BOOST: "1", NOX_DISABLE_RECENCY_BOOST: "1", NOX_SALIENCE_MODE: "off",
};
// Per-arm NOX_* environment, exactly (PROTOCOL §3 allow-list; §4 arm table). "@n" = units in the store.
export const ARMS = {
  "recon-3.11.3": { env: {}, trace: false, pkg: "3.11.3" },
  "A0-notrace": { env: {}, trace: false },
  A0: { env: {}, trace: true },
  F1: { env: { NOX_FTS_CANDIDATES: "@n" }, trace: true },
  D1: { env: { NOX_DEDUP_SKIP: "L1" }, trace: true },
  D2: { env: { NOX_DEDUP_SKIP: "L2" }, trace: true },
  D3: { env: { NOX_DEDUP_SKIP: "L3" }, trace: true },
  D4: { env: { NOX_DEDUP_SKIP: "L4" }, trace: true },
  "D-all": { env: { NOX_DEDUP_SKIP: "L1,L2,L3,L4" }, trace: true },
  "F1xD-all": { env: { NOX_FTS_CANDIDATES: "@n", NOX_DEDUP_SKIP: "L1,L2,L3,L4" }, trace: true },
  NEG: { env: { ...NEG_ENV }, trace: true },
  // fixture-only arms (switch fixtures, §6): package-side RRF switches, compared with the recomputer
  "fx-W2": { env: { NOX_RRF_W_SEM: "2" }, trace: true, fixtureOnly: true },
  "fx-K10": { env: { NOX_RRF_K: "10" }, trace: true, fixtureOnly: true },
  "U1-hyb": { env: {}, trace: true },
  "U1-D4": { env: { NOX_DEDUP_SKIP: "L4" }, trace: true },
};

const argv = process.argv.slice(2);
const mode = argv[0];
const arg = (name, dflt) => {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] : dflt;
};
const flag = (name) => argv.includes(`--${name}`);
const die = (code, msg) => {
  console.error(`[stage_d_arm] ${msg}`);
  process.exit(code);
};
const sha256 = (x) => crypto.createHash("sha256").update(x).digest("hex");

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

function tableExists(db, name) {
  return !!db.prepare("SELECT 1 FROM sqlite_master WHERE name = ?").get(name);
}
// LME_S G6 logical identity (noxmem_arm.mjs, unchanged).
function identity(db) {
  const h = (rows) => sha256(JSON.stringify(rows, (_, v) => (Buffer.isBuffer(v) ? sha256(v) : typeof v === "bigint" ? v.toString() : v)));
  const id = {
    chunks: h(db.prepare("SELECT * FROM chunks ORDER BY id").all()),
    fts_content: h(db.prepare("SELECT rowid, chunk_text, source_file, chunk_type FROM chunks_fts ORDER BY rowid").all()),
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

// --- protocol leg states from a trace (§3 "Leg states") --------------------------------------------------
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
// G8: zero_matches is valid for FTS only; on a fully vectorized store an empty dense list is a failure.
export const legValid = (leg, state) => state === "ran" || (leg === "fts" && state === "zero_matches");

function unitsFrom(ids, scoreOf, matchOf, srcOf, keys, integrity) {
  const seen = new Set();
  return ids.map((id, i) => {
    const row = srcOf.get(id);
    const m = row && /^corpus\/([0-9a-f]{12})\.md$/.exec(row.source_file);
    const sk = m ? (keys.map ? keys.map[m[1]] ?? null : m[1]) : null;
    if (!m || !sk || !keys.sessions.has(sk)) integrity.push(`unit ${id} has no session of this question (${row?.source_file})`);
    if (seen.has(id)) integrity.push(`unit ${id} repeated`);
    const score = scoreOf(id, i);
    if (!Number.isFinite(score)) integrity.push(`unit ${id} non-finite score`);
    seen.add(id);
    return { rank: i + 1, unit_id: String(id), session_key: sk, score, match_type: matchOf(id, i) };
  });
}

// ========================================================================================================
async function search() {
  const armName = arg("arm");
  const spec = ARMS[armName] ?? die(EXIT.integrity, `unknown arm ${armName}`);
  const fixture = flag("fixture");
  if (spec.fixtureOnly && !fixture) die(EXIT.integrity, `${armName} is a fixture-only arm`);
  const inject = arg("inject", null);
  if (inject && !fixture) die(EXIT.integrity, "--inject only with --fixture");
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  const att = path.resolve(arg("out") ?? die(EXIT.integrity, "--out required"));
  const pkgVersion = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
  const wantVersion = spec.pkg ?? "3.11.5";
  if (pkgVersion !== wantVersion) die(EXIT.integrity, `${armName} needs nox-mem ${wantVersion}, got ${pkgVersion}`);
  const question = JSON.parse(fs.readFileSync(path.join(store, "question.json"), "utf8"));
  // Session keys: session-file stores list them in `order`; U1 stores map turn file -> session in turn-map.json.
  const turnMapFile = path.join(store, "turn-map.json");
  const keys = fs.existsSync(turnMapFile)
    ? (() => { const tm = JSON.parse(fs.readFileSync(turnMapFile, "utf8")); return { sessions: new Set(question.sessions), map: Object.fromEntries(Object.entries(tm.files).map(([f, v]) => [f, v.session_key])) }; })()
    : { sessions: new Set(question.order), map: null };

  // --- environment allow-list: the NOX_* set is exactly the arm's ------------------------------------------
  const tracePath = path.join(att, "trace.jsonl");
  const want = { ...spec.env };
  if (spec.trace) want.NOX_SEARCH_TRACE = tracePath;
  if (fixture) want.NOX_EMBEDDING_DIM = process.env.NOX_EMBEDDING_DIM;
  const got = Object.fromEntries(Object.keys(process.env).filter((k) => k.startsWith("NOX_")).map((k) => [k, process.env[k]]));
  const nUnitsDeclared = Number(arg("n-units", NaN));
  for (const [k, v] of Object.entries(want)) {
    const expect = v === "@n" ? String(nUnitsDeclared) : v;
    if (got[k] !== expect) die(EXIT.integrity, `environment: ${k}=${got[k]} expected ${expect}`);
  }
  for (const k of Object.keys(got)) if (!(k in want)) die(EXIT.integrity, `forbidden environment variable set: ${k}`);
  if (process.env.GEMINI_API_KEY !== DUMMY_KEY) die(EXIT.integrity, "GEMINI_API_KEY must be the offline dummy in a replay arm");
  for (const k of Object.keys(process.env)) {
    if (/API_KEY|TOKEN|SECRET/i.test(k) && k !== "GEMINI_API_KEY") die(EXIT.integrity, `credential-like variable set: ${k}`);
  }

  // --- the query vector of the scored valid attempt (§3) -----------------------------------------------------
  const hist = JSON.parse(fs.readFileSync(path.resolve(arg("vector-from") ?? die(EXIT.integrity, "--vector-from required")), "utf8"));
  const qv = hist.query_vector;
  if (!Array.isArray(qv) || qv.length !== (fixture ? Number(process.env.NOX_EMBEDDING_DIM) : DIM) || !qv.every((x) => typeof x === "number" && Number.isFinite(x))) {
    die(EXIT.integrity, "vectors: the scored attempt's query_vector is missing, not finite or of the wrong dimension");
  }
  // sha256 of the float64 little-endian bytes (same in stage_d.py)
  const vectorSha = sha256(Buffer.from(new Float64Array(qv).buffer));
  const expectRequest = arg("expect-request", null) ? fs.readFileSync(path.resolve(arg("expect-request")), "utf8") : null;

  // --- store identity: preserved snapshot hash, then the disposable copy -------------------------------------
  if (fs.existsSync(att) && fs.readdirSync(att).length) die(EXIT.integrity, `attempt dir not empty: ${att}`);
  fs.mkdirSync(att, { recursive: true });
  for (const ext of ["-wal", "-shm", "-journal"]) {
    if (fs.existsSync(path.join(store, "snapshot.db" + ext))) die(EXIT.integrity, `store identity: snapshot has a ${ext} file beside it`);
  }
  const snapBytes = fs.readFileSync(path.join(store, "snapshot.db"));
  const snapSha = sha256(snapBytes);
  const wantSnap = arg("snapshot-sha256", null);
  if (!fixture && snapSha !== wantSnap) die(EXIT.integrity, `store identity: snapshot sha256 ${snapSha} differs from the manifest ${wantSnap}`);
  const dbPath = path.join(att, "nox.db");
  fs.writeFileSync(dbPath, snapBytes);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");

  // --- offline interceptor: answers the query embedding with the preserved vector; anything else fails -------
  const calls = [];
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    const body = typeof init?.body === "string" ? init.body : null;
    const rec = { url_path: (() => { try { return new URL(u).pathname; } catch { return "?"; } })(), req_chars: body?.length ?? null, body_sha256: body ? sha256(body) : null };
    calls.push(rec);
    let j = null;
    try { j = body ? JSON.parse(body) : null; } catch { /* unexpected */ }
    const isQueryEmbed = rec.url_path.endsWith(":embedContent") && j?.taskType === "RETRIEVAL_QUERY";
    if (!isQueryEmbed) {
      rec.unexpected = true;
      throw new Error(`offline interceptor: unexpected request ${rec.url_path}`);
    }
    rec.body = body;
    if (inject === "embed_fail") {
      rec.injected = true;
      throw new Error("offline interceptor: injected embedding failure");
    }
    return new Response(JSON.stringify({ embedding: { values: qv } }), { status: 200, headers: { "Content-Type": "application/json" } });
  };

  const warnings = [];
  const realErr = console.error;
  console.error = (...a) => {
    warnings.push(a.map(String).join(" "));
    realErr(...a);
  };

  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const { getDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { searchHybrid } = await imp("search.js");
  const db = getDb();

  const ingestReport = fixture ? null : JSON.parse(fs.readFileSync(path.join(store, "ingest-report.json"), "utf8"));
  if (inject === "empty_vec") db.prepare("DELETE FROM vec_chunk_map").run();
  const before = identity(db);
  if (ingestReport && !sameIdentity(before, ingestReport.identity)) die(EXIT.integrity, "store identity (G6): logical identity at open differs from ingest");
  const nUnits = db.prepare("SELECT count(*) AS n FROM chunks").get().n;
  if (Number.isFinite(nUnitsDeclared) && nUnits !== nUnitsDeclared) die(EXIT.integrity, `store has ${nUnits} chunks, question.json declares ${nUnitsDeclared}`);

  // SQL-level leg instrumentation (as LME_S G8 C), plus fixture error injection.
  const legRuns = [];
  const realPrepare = db.prepare.bind(db);
  db.prepare = (sql) => {
    const isFts = /FROM\s+chunks_fts[\s\S]*MATCH/i.test(sql);
    if (isFts && inject === "prepare_throws") throw new Error("injected: prepare throws");
    const stmt = realPrepare(sql);
    const leg = isFts ? "fts" : /vec_chunks[\s\S]*MATCH|MATCH[\s\S]*vec_chunks/i.test(sql) ? "knn" : null;
    if (!leg) return stmt;
    const realAll = stmt.all.bind(stmt);
    stmt.all = (...p) => {
      const via = leg === "fts" && /searchSemantic/.test(new Error().stack ?? "") ? "dense_fallback" : leg;
      const r = { leg: via, param_sha256: typeof p[0] === "string" ? sha256(p[0]) : null, param: leg === "fts" && typeof p[0] === "string" ? p[0] : undefined };
      legRuns.push(r);
      try {
        if (leg === "fts" && inject === "all_throws") throw new Error("injected: all throws");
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

  const queryText = question.query;
  const t0 = process.hrtime.bigint();
  let results = null;
  let searchError = null;
  try {
    results = await searchHybrid(queryText, nUnits, false, undefined, { surface: "eval" });
  } catch (e) {
    searchError = String(e?.message ?? e);
  }
  const searchMs = Number(process.hrtime.bigint() - t0) / 1e6;
  db.prepare = realPrepare;
  console.error = realErr;

  const after = identity(db);
  if (!inject && !sameIdentity(before, after)) die(EXIT.integrity, "store identity (G6): ranking state changed by the search");

  // --- trace -----------------------------------------------------------------------------------------------
  let trace = null;
  if (spec.trace) {
    const lines = fs.existsSync(tracePath) ? fs.readFileSync(tracePath, "utf8").split("\n").filter(Boolean) : [];
    if (lines.length !== 1 && !searchError) die(EXIT.integrity, `trace: expected one line, found ${lines.length}`);
    trace = lines.length ? JSON.parse(lines[0]) : null;
  }

  // --- leg states (G8) ---------------------------------------------------------------------------------------
  const ftsRuns = legRuns.filter((r) => r.leg === "fts");
  const knnRuns = legRuns.filter((r) => r.leg === "knn");
  const denseFailedSql = legRuns.some((r) => r.leg === "dense_fallback") ||
    warnings.some((w) => w.includes("Semantic search failed") || w.includes("Vector index empty"));
  let legs;
  if (trace) {
    legs = { fts: ftsLegState(trace.fts?.[0]), dense: denseLegState(trace.dense), fts_batches: trace.fts?.length ?? 0 };
  } else {
    const sqlState = (runs) => (runs.length === 0 ? "not_run" : runs.some((r) => r.error) ? "sql_error" : runs.some((r) => r.rows > 0) ? "ran" : "zero_matches");
    legs = { fts: sqlState(ftsRuns), dense: denseFailedSql ? "fallback" : sqlState(knnRuns), fts_batches: ftsRuns.length };
  }
  // The two instruments must agree (trace vs SQL wrappers).
  const legDisagree = [];
  if (trace) {
    if (denseFailedSql !== (legs.dense === "fallback")) legDisagree.push(`dense: trace ${legs.dense}, sql fallback ${denseFailedSql}`);
    if (ftsRuns.some((r) => r.error) !== (legs.fts === "sql_error")) legDisagree.push(`fts: trace ${legs.fts}, sql error ${ftsRuns.some((r) => r.error)}`);
  }
  const technical = !!searchError || !legValid("fts", legs.fts) || !legValid("dense", legs.dense) || legs.fts_batches !== 1 || legDisagree.length > 0;

  // --- vectors gate: one request, equal to the reconstruction; KNN param equals the historical one -------------
  const vec = { vector_sha256: vectorSha, requests: calls.map(({ body, ...c }) => c) };
  const vecErrors = [];
  if (!inject) {
    if (calls.length !== 1) vecErrors.push(`${calls.length} provider requests, expected 1`);
    if (calls.some((c) => c.unexpected)) vecErrors.push("unexpected request");
    const body = calls[0]?.body ?? null;
    vec.request_body_sha256 = body ? sha256(body) : null;
    vec.request_body = body;
    if (expectRequest !== null && body !== expectRequest) vecErrors.push("request body differs from the 3.11.3 reconstruction");
    const histEmbeds = (hist.provider_calls ?? []).filter((c) => c.kind === "embed");
    const histChars = [...new Set(histEmbeds.map((c) => c.req_chars))];
    if (!fixture) {
      if (histChars.length !== 1) vecErrors.push(`historical embed req_chars ambiguous: ${JSON.stringify(histChars)}`);
      else if (body && body.length !== histChars[0]) vecErrors.push(`req_chars ${body.length} != historical ${histChars[0]}`);
      vec.historical_req_chars = histChars[0] ?? null;
      const histKnn = (hist.leg_runs ?? []).filter((r) => r.leg === "knn").map((r) => sha256(r.param));
      const nowKnn = knnRuns.map((r) => r.param_sha256);
      vec.knn_param_equal = JSON.stringify(histKnn) === JSON.stringify(nowKnn);
      if (!vec.knn_param_equal) vecErrors.push("KNN parameter differs from the historical one");
    }
  }

  // --- units (G5) ------------------------------------------------------------------------------------------
  const integrity = [];
  const srcOf = db.prepare("SELECT source_file FROM chunks WHERE id = ?");
  let units = [];
  if (results && !technical) {
    units = unitsFrom(results.map((r) => r.id), (id, i) => results[i].score, (id, i) => results[i].match_type ?? null, srcOf, keys, integrity);
  }

  // --- A0 extras: opportunity counts, L-raw, offline arms -----------------------------------------------------
  let offline = null;
  if ((armName === "A0" || armName === "U1-hyb") && trace && !technical) {
    offline = offlineArms({ db, trace, nUnits, qv, srcOf, keys, integrity, pkg: imp, armName });
    offline = await offline;
  }

  const out = {
    arm: armName, store_key: question.store_key, package_version: pkgVersion, package_inventory: inventory(pkg),
    env: Object.fromEntries(Object.entries(got).map(([k, v]) => [k, k === "NOX_SEARCH_TRACE" ? "<attempt>/trace.jsonl" : v])),
    requested_depth: nUnits, returned: units.length, search_ms: searchMs,
    state: technical ? "technical_failure" : "valid", search_error: searchError, legs, leg_disagreement: legDisagree,
    leg_runs: legRuns.map(({ param, ...r }) => r), warnings, vectors: { ...vec, request_body: undefined }, vector_errors: vecErrors,
    snapshot_sha256: snapSha, identity_before: before, identity_equal_after: sameIdentity(before, after),
    units: technical ? [] : units, integrity, inject,
  };
  if (vec.request_body) fs.writeFileSync(path.join(att, "request.json"), vec.request_body);
  fs.writeFileSync(path.join(att, "result.json"), JSON.stringify(out));
  if (offline) fs.writeFileSync(path.join(att, "offline.json"), JSON.stringify(offline));
  // the disposable copy goes; the result and the trace stay
  try {
    const { closeDb } = await imp("db.js");
    closeDb?.();
  } catch { /* ignore */ }
  for (const ext of ["", "-wal", "-shm"]) fs.rmSync(dbPath + ext, { force: true });
  if (integrity.length) die(EXIT.integrity, `G5: ${integrity.slice(0, 3).join("; ")}`);
  if (vecErrors.length) die(EXIT.integrity, `vectors: ${vecErrors.join("; ")}`);
  console.log(JSON.stringify({ store_key: question.store_key, arm: armName, state: out.state, returned: units.length, legs }));
  process.exit(technical ? EXIT.technical : EXIT.ok);
}

// L-raw (PROTOCOL §4): exact full scan of every mapped vector with the vec_chunks metric (vec0 default: L2), float32
// query (the same JSON the KNN received), ascending distance, ties by chunk id. Used by the A0/U1-hyb offline arms
// and, unchanged, by the offline U1-raw mode (amendment 1b).
function scanRaw({ db, qv, nUnits, srcOf, keys, integrity }) {
  const vecSql = db.prepare("SELECT sql FROM sqlite_master WHERE name = 'vec_chunks'").get()?.sql ?? null;
  const metric = /distance_metric\s*=\s*(\w+)/i.exec(vecSql ?? "")?.[1]?.toLowerCase() ?? "l2";
  const fn = metric === "cosine" ? "vec_distance_cosine" : metric === "l1" ? "vec_distance_l1" : "vec_distance_l2";
  const qjson = JSON.stringify(Array.from(new Float32Array(qv)));
  const raw = db.prepare(`SELECT m.chunk_id AS id, ${fn}(v.embedding, ?) AS d FROM vec_chunks v JOIN vec_chunk_map m ON m.vec_rowid = v.rowid`).all(qjson);
  const nMapped = db.prepare("SELECT count(*) AS n FROM vec_chunk_map").get().n;
  const nonFinite = raw.filter((r) => !Number.isFinite(r.d)).length;
  raw.sort((a, b) => a.d - b.d || a.id - b.id);
  const lraw = { metric, fn, mapped: nMapped, scanned: raw.length, non_finite: nonFinite, chunks: nUnits };
  const valid = nonFinite === 0 && raw.length === nMapped && nMapped === nUnits;
  const units = valid ? unitsFrom(raw.map((r) => r.id), (id, i) => raw[i].d, () => "raw_l2", srcOf, keys, integrity) : null;
  return { units, lraw, valid, rawD: new Map(raw.map((r) => [r.id, r.d])) };
}

// ========================================================================================================
async function offlineArms({ db, trace, nUnits, qv, srcOf, keys, integrity, pkg }) {
  const { dedupe } = await pkg("search-dedup.js");
  if (process.env.NOX_DEDUP_SKIP) throw new Error("offline arms need every dedupe layer on");
  const rowStmt = db.prepare("SELECT id, source_file, chunk_text, chunk_type, section FROM chunks WHERE id = ?");
  const rows = new Map();
  const rowOf = (id) => {
    if (!rows.has(id)) rows.set(id, rowStmt.get(id) ?? null);
    return rows.get(id);
  };
  const fts = trace.fts[0];
  const dense = trace.dense;
  const ftsScore = new Map(fts.candidates.map((c) => [c.id, c.score]));
  const denseScore = new Map(dense.candidates.map((c) => [c.id, c.score]));
  const lists = [{ kind: "fts", ids: fts.returned }, { kind: "dense", ids: dense.returned }];
  const asUnits = (final) => unitsFrom(final.map((r) => r.id), (id, i) => final[i].score, (id, i) => final[i].match_type, srcOf, keys, integrity);
  const run = (ls, params) => asUnits(recompute(ls, params, rowOf, nUnits, dedupe).final);

  const arms = {
    "L-fts": unitsFrom(fts.returned, (id) => ftsScore.get(id), () => "fts", srcOf, keys, integrity),
    "L-sem": unitsFrom(dense.returned, (id) => denseScore.get(id), () => "semantic", srcOf, keys, integrity),
    "A0-recomputed": run(lists, { k: 60, wFts: 1, wSem: 1 }),
    "L-fts-p": run([lists[0]], { k: 60, wFts: 1, wSem: 1 }),
    "L-sem-p": run([lists[1]], { k: 60, wFts: 1, wSem: 1 }),
    "R-w2": run(lists, { k: 60, wFts: 1, wSem: 2 }),
    "R-k10": run(lists, { k: 10, wFts: 1, wSem: 1 }),
  };

  // L-raw: exact full scan (scanRaw below, shared with the offline U1-raw mode).
  const { units: lrawUnits, lraw, valid: lrawValid, rawD } = scanRaw({ db, qv, nUnits, srcOf, keys, integrity });
  arms["L-raw"] = lrawUnits;
  // sanity: the KNN distances in the trace equal the full-scan distances for the same ids
  lraw.max_abs_diff_vs_knn = Math.max(0, ...dense.candidates.map((c) => Math.abs((rawD.get(c.id) ?? Infinity) - c.distance)));

  // Real-question opportunities (§6): F1 counted with A0's MATCH, JOIN and params, no LIMIT.
  const att0 = fts.attempts?.[0] ?? null;
  let f1 = null;
  if (att0) {
    const all = db.prepare(`SELECT c.id, bm25(chunks_fts, 1.0, 0.5, 0.5) AS rank FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid WHERE chunks_fts MATCH ? ORDER BY rank`).all(...att0.params);
    const cap = trace.switches.ftsCandidates;
    f1 = {
      cap, total_matches: all.length, opportunity: all.length > cap,
      boundary_tie: all.length > cap && all[cap - 1].rank === all[cap].rank,
      bm25_at_cap: all[cap - 1]?.rank ?? null, bm25_after_cap: all[cap]?.rank ?? null,
    };
  }
  const layerDrops = Object.fromEntries((trace.dedupe?.layers ?? []).map((l) => [l.layer, l.dropped.filter((d) => d.reason.startsWith(`${l.layer}:`)).map((d) => d.id)]));
  const fusionCollisions = trace.fusion.keys.filter((k) => k.mergedIds.length > 1).length;

  // offline parity with A0 (ids, order, sessions, scores, match_type)
  const finalA0 = trace.final;
  const parity = JSON.stringify(arms["A0-recomputed"].map((u) => [u.unit_id, u.session_key, u.score, u.match_type]));
  return { arms, l_raw: lraw, l_raw_valid: lrawValid, opportunities: { f1, dedupe_layer_drops: layerDrops, fusion_collisions: fusionCollisions }, parity_key: sha256(parity), final_a0_len: finalA0.length };
}

// ========================================================================================================
async function ingestU1() {
  const { ingestU1: run } = await import("./u1_ingest.mjs");
  await run({ arg, die, EXIT, sha256, inventory, identity, tableExists });
}

// ========================================================================================================
// Offline U1-raw (amendment 1b): the exact full scan of a U1 store with the replayed query vector, independent of
// the U1-hyb search state. No provider call (the offline dummy key, and the caller runs it with the network blocked).
async function u1raw() {
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  const att = path.resolve(arg("out") ?? die(EXIT.integrity, "--out required"));
  const pkgVersion = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
  if (pkgVersion !== "3.11.5") die(EXIT.integrity, `U1-raw needs nox-mem 3.11.5, got ${pkgVersion}`);
  if (process.env.GEMINI_API_KEY !== DUMMY_KEY) die(EXIT.integrity, "GEMINI_API_KEY must be the offline dummy");
  for (const k of Object.keys(process.env)) {
    if (k.startsWith("NOX_")) die(EXIT.integrity, `forbidden environment variable set: ${k}`);
    if (/API_KEY|TOKEN|SECRET/i.test(k) && k !== "GEMINI_API_KEY") die(EXIT.integrity, `credential-like variable set: ${k}`);
  }
  const question = JSON.parse(fs.readFileSync(path.join(store, "question.json"), "utf8"));
  const tm = JSON.parse(fs.readFileSync(path.join(store, "turn-map.json"), "utf8"));
  const keys = { sessions: new Set(question.sessions), map: Object.fromEntries(Object.entries(tm.files).map(([f, v]) => [f, v.session_key])) };
  const hist = JSON.parse(fs.readFileSync(path.resolve(arg("vector-from") ?? die(EXIT.integrity, "--vector-from required")), "utf8"));
  const qv = hist.query_vector;
  if (!Array.isArray(qv) || qv.length !== DIM || !qv.every((x) => typeof x === "number" && Number.isFinite(x))) die(EXIT.integrity, "vectors: query_vector missing, not finite or of the wrong dimension");
  const vectorSha = sha256(Buffer.from(new Float64Array(qv).buffer));
  if (arg("vector-sha256") && arg("vector-sha256") !== vectorSha) die(EXIT.integrity, "vectors: sha256 differs from the plan");
  if (fs.existsSync(att) && fs.readdirSync(att).length) die(EXIT.integrity, `attempt dir not empty: ${att}`);
  fs.mkdirSync(att, { recursive: true });
  for (const ext of ["-wal", "-shm", "-journal"]) {
    if (fs.existsSync(path.join(store, "snapshot.db" + ext))) die(EXIT.integrity, `store identity: snapshot has a ${ext} file beside it`);
  }
  const snapBytes = fs.readFileSync(path.join(store, "snapshot.db"));
  const snapSha = sha256(snapBytes);
  if (snapSha !== arg("snapshot-sha256", null)) die(EXIT.integrity, `store identity: snapshot sha256 ${snapSha} differs from the manifest`);
  const dbPath = path.join(att, "nox.db");
  fs.writeFileSync(dbPath, snapBytes);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");
  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const { getDb, DB_PATH, closeDb } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const db = getDb();
  const nUnits = db.prepare("SELECT count(*) AS n FROM chunks").get().n;
  const declared = Number(arg("n-units", NaN));
  if (Number.isFinite(declared) && nUnits !== declared) die(EXIT.integrity, `store has ${nUnits} chunks, plan declares ${declared}`);
  const srcOf = db.prepare("SELECT source_file FROM chunks WHERE id = ?");
  const integrity = [];
  const { units, lraw, valid } = scanRaw({ db, qv, nUnits, srcOf, keys, integrity });
  const out = { arm: "U1-raw", store_key: question.store_key, package_version: pkgVersion, vector_sha256: vectorSha, snapshot_sha256: snapSha,
    l_raw: lraw, valid: valid && !integrity.length, integrity, units: units ?? [] };
  fs.writeFileSync(path.join(att, "u1raw.json"), JSON.stringify(out));
  try { closeDb?.(); } catch { /* ignore */ }
  for (const ext of ["", "-wal", "-shm"]) fs.rmSync(dbPath + ext, { force: true });
  if (integrity.length) die(EXIT.integrity, `G5: ${integrity.slice(0, 3).join("; ")}`);
  console.log(JSON.stringify({ store_key: question.store_key, arm: "U1-raw", valid, returned: out.units.length, l_raw: lraw }));
  process.exit(valid ? EXIT.ok : EXIT.technical);
}

if (mode === "search") await search();
else if (mode === "ingest-u1") await ingestU1();
else if (mode === "u1-raw") await u1raw();
else die(EXIT.integrity, "mode must be search, ingest-u1 or u1-raw");
