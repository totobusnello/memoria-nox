#!/usr/bin/env node
// N arm of protocol v3: the released nox-mem package at its defaults, one file per turn, one store per history.
//   ingest --pkg P --store DIR --docs FILE --out FILE     FILE: [document string per turn]
//   search --pkg P --store DIR --queries FILE --out FILE  FILE: [{qkey, query}]
// The package's getDb() is a per-process singleton, so one process per store and step. No NOX_* switch is set
// except the database path and, in search, the observational NOX_SEARCH_TRACE. No text is written to --out.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const mode = argv[0];
const arg = (n) => {
  const i = argv.indexOf(`--${n}`);
  if (i < 0) throw new Error(`--${n} required`);
  return path.resolve(argv[i + 1]);
};
const PKG_VERSION = "3.11.6";
const TOP_K = 10;
const RETRIES = 2;
const turnFile = (i) => `t${String(i).padStart(4, "0")}.md`;
export const turnOf = (source) => Number(/(?:^|\/)t(\d{4})\.md$/.exec(source)?.[1] ?? NaN);

const pkg = arg("pkg");
const version = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
if (version !== PKG_VERSION) throw new Error(`needs nox-mem ${PKG_VERSION}, got ${version}`);
const stray = Object.keys(process.env).filter((k) => k.startsWith("NOX_"));
if (stray.length) throw new Error(`NOX_ variables set: ${stray}`);

// meter: every HTTP request of the process
let calls = [];
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => {
  const u = new URL(String(url));
  const body = typeof init?.body === "string" ? JSON.parse(init.body) : {};
  const items = body.requests ?? [body];
  const [model, method = ""] = u.pathname.split("/").pop().split(":");
  const rec = {
    kind: method.toLowerCase().includes("embed") ? "embed" : "other", model, host: u.hostname, status: null,
    chars: items.reduce((a, r) => a + (r.content?.parts ?? []).reduce((b, p) => b + (p.text?.length ?? 0), 0), 0),
  };
  calls.push(rec);
  const t = Date.now();
  try {
    const res = await realFetch(url, init);
    rec.status = res.status;
    return res;
  } finally {
    rec.ms = Date.now() - t;
  }
};
const take = () => calls.splice(0);

const store = arg("store");
if (mode === "ingest" && fs.existsSync(store)) throw new Error(`${store} exists: refusing to ingest twice`);
const corpus = path.join(store, "ws", "corpus");
process.env.NOX_DB_PATH = path.join(store, "nox.db");
process.env.OPENCLAW_WORKSPACE = path.join(store, "ws");
const tracePath = path.join(store, `trace-${process.pid}.jsonl`);
if (mode === "search") process.env.NOX_SEARCH_TRACE = tracePath;
fs.mkdirSync(corpus, { recursive: true });

const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
const { getDb, closeDb, DB_PATH } = await imp("db.js");
if (path.resolve(DB_PATH) !== process.env.NOX_DB_PATH) throw new Error(`package resolved DB_PATH ${DB_PATH}`);
const db = getDb();

async function ingest() {
  const docs = JSON.parse(fs.readFileSync(arg("docs"), "utf8"));
  const { ingestFile } = await imp("ingest.js");
  const { vectorize } = await imp("vectorize.js");
  const perTurn = [];
  for (const [i, doc] of docs.entries()) {
    const file = path.join(corpus, turnFile(i));
    fs.writeFileSync(file, doc);
    const t = Date.now();
    let error = null;
    try {
      await ingestFile(file);
    } catch (e) {
      error = e.constructor.name;
    }
    perTurn.push({ turn: i, ms: Date.now() - t, error, calls: take() });
  }
  const hasVec = () => !!db.prepare("SELECT 1 FROM sqlite_master WHERE name = 'vec_chunk_map'").get();
  const missing = () => (hasVec()
    ? db.prepare("SELECT count(*) AS n FROM chunks c WHERE NOT EXISTS (SELECT 1 FROM vec_chunk_map m WHERE m.chunk_id = c.id)").get().n
    : db.prepare("SELECT count(*) AS n FROM chunks").get().n);
  // chunks whose inline embedding failed: the package's own completion pass, up to two times
  const completion = [];
  for (let n = 0; n < RETRIES && missing() > 0; n++) {
    const t = Date.now();
    await vectorize({});
    completion.push({ ms: Date.now() - t, calls: take() });
  }
  const sources = db.prepare("SELECT source_file, count(*) AS n FROM chunks GROUP BY source_file").all();
  const dims = hasVec() ? db.prepare("SELECT DISTINCT length(embedding) / 4 AS d FROM vec_chunks").all().map((r) => r.d) : [];
  return {
    arm: "N", turns: docs.length, per_turn: perTurn, completion,
    store: {
      records: sources.length, turns_with_record: new Set(sources.map((s) => turnOf(s.source_file))).size,
      chunks: sources.reduce((a, s) => a + s.n, 0), chunks_without_vector: missing(),
    },
    config: { package_version: version, top_k: TOP_K, embedding_dims: dims, env_switches: "none" },
  };
}

async function search() {
  const { searchHybrid } = await imp("search.js");
  const source = db.prepare("SELECT source_file FROM chunks WHERE id = ?");
  const count = () => db.prepare("SELECT count(*) AS n FROM chunks").get().n;
  const before = count();
  if (!before) throw new Error("store is empty");
  take();
  const out = [];
  let switches = null;
  for (const q of JSON.parse(fs.readFileSync(arg("queries"), "utf8"))) {
    const rec = { qkey: q.qkey, attempts: 0, error: null, results: [] };
    const t = Date.now();
    for (let n = 0; n <= RETRIES && !rec.results.length; n++) {
      rec.attempts++;
      rec.error = null;
      fs.rmSync(tracePath, { force: true });
      try {
        const results = await searchHybrid(q.query, TOP_K, false, undefined, { surface: "eval" });
        // the trace holds the query and text prefixes: only states, ids and numbers are kept
        const trace = JSON.parse(fs.readFileSync(tracePath, "utf8").split("\n")[0]);
        switches = { ...trace.switches, variants: trace.expansion.variants.length };
        rec.leg_states = { dense: trace.dense?.states, lexical: trace.fts.map((f) => f.states) };
        rec.results = results.map((r) => {
          const contributions = trace.fusion.keys.find((k) => k.representativeId === r.id)?.contributions ?? [];
          const sum = (p) => contributions.filter((c) => p(c.list)).reduce((a, c) => a + c.rrf, 0);
          return {
            turns: [turnOf(source.get(r.id).source_file)], score: r.score,
            legs: { dense: sum((l) => l === "dense"), lexical: sum((l) => l.startsWith("fts")) },
          };
        });
      } catch (e) {
        rec.error = e.constructor.name;
      }
    }
    rec.ms = Date.now() - t;
    rec.calls = take();
    const ranked = [];
    for (const r of rec.results) for (const x of [...r.turns].sort((a, b) => a - b)) if (!ranked.includes(x)) ranked.push(x);
    rec.ranked_turns = ranked.slice(0, TOP_K);
    out.push(rec);
  }
  if (count() !== before) throw new Error("search changed the store");
  return { arm: "N", queries: out, config: { package_version: version, top_k: TOP_K, switches } };
}

const result = mode === "ingest" ? await ingest() : await search();
closeDb();
fs.writeFileSync(arg("out"), JSON.stringify(result));
