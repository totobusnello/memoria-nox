#!/usr/bin/env node
// N arm of protocol v3: the released nox-mem package at its defaults, one file per turn, one store per history.
//   ingest --pkg P --store DIR --docs FILE --out FILE     FILE: [document string per turn]
//   search --pkg P --store DIR --queries FILE --out FILE  FILE: [{qkey, query}]
// The package's getDb() is a per-process singleton, so one process per store and step. No NOX_* switch is set
// except the database path and, in search, the observational NOX_SEARCH_TRACE. No text is written to --out.
// Optional: --calls FILE logs every request before and after it is sent; --journal FILE makes ingest resumable;
// --budget USD with --usd-per-char X stops (exit 3) before the next paid operation once the budget is spent.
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
const BUDGET_EXIT = 3;
const turnFile = (i) => `t${String(i).padStart(4, "0")}.md`;
export const turnOf = (source) => Number(/(?:^|\/)t(\d{4})\.md$/.exec(source)?.[1] ?? NaN);

const pkg = arg("pkg");
const version = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
if (version !== PKG_VERSION) throw new Error(`needs nox-mem ${PKG_VERSION}, got ${version}`);
const stray = Object.keys(process.env).filter((k) => k.startsWith("NOX_"));
if (stray.length) throw new Error(`NOX_ variables set: ${stray}`);

const opt = (n) => (argv.includes(`--${n}`) ? argv[argv.indexOf(`--${n}`) + 1] : null);
// crash-safe append, same format as journal.py
const append = (file, row) => {
  const fd = fs.openSync(file, "a");
  fs.writeSync(fd, `${JSON.stringify(row)}\n`);
  fs.fsyncSync(fd);
  fs.closeSync(fd);
};
const readLines = (file) => {
  if (!file || !fs.existsSync(file)) return [];
  const raw = fs.readFileSync(file, "utf8");
  const whole = raw.slice(0, raw.lastIndexOf("\n") + 1);
  if (whole !== raw) fs.truncateSync(file, Buffer.byteLength(whole));
  return whole.split("\n").filter(Boolean).map((l) => JSON.parse(l));
};
const writeAtomic = (file, text) => {
  const fd = fs.openSync(`${file}.tmp`, "w");
  fs.writeFileSync(fd, text);
  fs.fsyncSync(fd);
  fs.closeSync(fd);
  fs.renameSync(`${file}.tmp`, file);
};
const callLog = opt("calls");
const budget = opt("budget") === null ? Infinity : Number(opt("budget"));
const usdPerChar = Number(opt("usd-per-char") ?? 0);
let spent = 0;
const overBudget = () => spent >= budget;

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
  const cid = `${process.pid}-${calls.length}-${process.hrtime.bigint()}`;
  if (callLog) append(callLog, { cid, phase: "start", kind: rec.kind === "embed" ? "embed" : "llm",
    bytes: Buffer.byteLength(init?.body ?? "") });
  const t = Date.now();
  try {
    const res = await realFetch(url, init);
    rec.status = res.status;
    return res;
  } finally {
    rec.ms = Date.now() - t;
    if (rec.status >= 200 && rec.status < 300) spent += rec.chars * usdPerChar;
    if (callLog) append(callLog, { cid, phase: "end", ...rec });
  }
};
const take = () => calls.splice(0);

const store = arg("store");
const journalFile = opt("journal");
if (mode === "ingest" && fs.existsSync(store)) {
  if (!journalFile) throw new Error(`${store} exists: refusing to ingest twice`);
  if (!readLines(journalFile).length) fs.rmSync(store, { recursive: true }); // nothing finished in it
} else if (mode === "ingest" && readLines(journalFile).length) {
  throw new Error("the journal has turns but the store is gone");
}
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
  // resume: a journaled turn is not paid again, unless the crash took its chunks. Re-ingesting the turn that was in
  // flight is idempotent (the package syncs chunks by source file; a missing vector is filled by the pass below).
  const stored = () => new Set(db.prepare("SELECT DISTINCT source_file FROM chunks").all().map((r) => turnOf(r.source_file)));
  const have = stored();
  const done = new Map(readLines(journalFile).filter((r) => r.error || have.has(r.turn)).map((r) => [r.turn, r]));
  take();
  const perTurn = [];
  for (const [i, doc] of docs.entries()) {
    if (done.has(i)) {
      perTurn.push(done.get(i));
      continue;
    }
    const file = path.join(corpus, turnFile(i));
    fs.writeFileSync(file, doc);
    const t = Date.now();
    const rec = { turn: i, attempts: 0, error: null, calls: [] };
    for (let n = 0; n <= RETRIES; n++) {
      if (overBudget()) process.exit(BUDGET_EXIT);
      rec.attempts++;
      rec.error = null;
      try {
        await ingestFile(file);
      } catch (e) {
        rec.error = e.constructor.name;
      }
      rec.calls.push(...take());
      if (!rec.error) break;
    }
    rec.ms = Date.now() - t;
    perTurn.push(rec);
    if (journalFile) append(journalFile, rec);
  }
  const hasVec = () => !!db.prepare("SELECT 1 FROM sqlite_master WHERE name = 'vec_chunk_map'").get();
  const missing = () => (hasVec()
    ? db.prepare("SELECT count(*) AS n FROM chunks c WHERE NOT EXISTS (SELECT 1 FROM vec_chunk_map m WHERE m.chunk_id = c.id)").get().n
    : db.prepare("SELECT count(*) AS n FROM chunks").get().n);
  // chunks whose inline embedding failed: the package's own completion pass, up to two times
  const completion = [];
  for (let n = 0; n < RETRIES && missing() > 0; n++) {
    if (overBudget()) process.exit(BUDGET_EXIT);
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
      if (overBudget()) process.exit(BUDGET_EXIT);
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
writeAtomic(arg("out"), JSON.stringify(result));
