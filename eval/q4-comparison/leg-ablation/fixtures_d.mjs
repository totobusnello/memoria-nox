#!/usr/bin/env node
// Switch fixtures of the leg-ablation study (PROTOCOL.md §6 "Switch fixtures"), study side. They run the
// stage D driver itself (stage_d_arm.mjs --fixture) on synthetic stores built with nox-mem 3.11.5's own
// schema, a deterministic 8-d embedding space and the offline interceptor (no network, no provider).
//
//   run --pkg <node_modules/nox-mem> --root <empty dir> [--node <node binary>]
//       Builds the stores, runs every arm/injection, prints one JSON report; exit 0 only if every check passes.
//   build --pkg P --dir D --kind main|l3        (child process: one store per process, getDb() is a singleton)
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { recompute } from "./recompute.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DIM = 8;
const DUMMY_KEY = "offline-replay-no-network";
const argv = process.argv.slice(2);
const arg = (n, d) => (argv.indexOf(`--${n}`) >= 0 ? argv[argv.indexOf(`--${n}`) + 1] : d);
const unit = (theta) => { const v = new Array(DIM).fill(0); v[0] = Math.cos(theta); v[1] = Math.sin(theta); return v; };
const key = (i) => `f${String(i).padStart(11, "0")}`.replace(/[^0-9a-f]/g, "f").slice(0, 12);

function chunksFor(kind) {
  const out = [];
  let f = 0;
  const file = () => key(++f);
  if (kind === "main") {
    // 24 one-chunk files matching "alpha": more than 20 FTS matches (F1).
    for (let i = 1; i <= 24; i++) {
      const n = String(i).padStart(2, "0");
      out.push({ file: file(), type: "other", text: `alpha m${n} ` + "alpha ".repeat(i % 5) + `filler${n} `.repeat(3) + `word${n} `.repeat(i % 4), theta: 0.05 * (25 - i) });
    }
    // 5 chunks of one file: L1 keeps 3, L4 keeps 2.
    const big = file();
    for (let j = 1; j <= 5; j++) out.push({ file: big, type: "other", text: `alpha alpha alpha big${j} marker${j} ${"pad ".repeat(j)}`, theta: 0.01 * j, tag: `big${j}` });
    // Near duplicates (same first 180 characters) in two files: L2 drops the second.
    const prefix = ("alpha near duplicate sentence about the zebra migration in the spring season " + "x ".repeat(60)).slice(0, 190);
    out.push({ file: file(), type: "other", text: prefix + " tail-a", theta: 0.31, tag: "dupA" });
    out.push({ file: file(), type: "other", text: prefix + " tail-b", theta: 0.32, tag: "dupB" });
    // A boosted chunk: chunk_type in BOOST_TYPES and a source_date inside the 7-day recency window (NEG).
    out.push({ file: file(), type: "lesson", text: "alpha alpha alpha alpha alpha alpha boosted lesson chunk", theta: 0.6, tag: "boosted", recent: true });
    // A matching chunk WITHOUT a vector: FTS-only, so its RRF term 1/(k+r+1) ties with the dense-only filler
    // at the same rank r (an RRF tie broken by first insertion).
    out.push({ file: file(), type: "other", text: "alpha alpha alpha alpha tie probe without vector", theta: null, tag: "novec" });
    // 40 fillers without "alpha" (gives the term a positive IDF) closest to the query vector: dense-only.
    for (let j = 1; j <= 40; j++) out.push({ file: file(), type: "other", text: `filler text number ${j} about kiwi${j} and mango${j}`, theta: 0.0001 * j });
    // Semantic-only chunks.
    for (let j = 1; j <= 3; j++) out.push({ file: file(), type: "other", text: `zebra semantic only ${j}`, theta: 0.001 * j });
  } else {
    // L3: 8 'lesson' + 2 'note', one file each, every text distinct; lessons rank first in both legs, so
    // with limit 10 the type cap ceil(0.6 * 10) = 6 benches lessons 7-8 behind the notes.
    const words = ["amber", "basil", "cedar", "delta", "ember", "fjord", "grove", "heron", "ivory", "jasper"];
    for (let j = 0; j < 8; j++) out.push({ file: file(), type: "lesson", text: `alpha ${words[j]} lesson text ${j} ${words[(j + 3) % 10]} unique${j}`, theta: 0.01 * (j + 1), tag: `lesson${j + 1}` });
    // the notes do not match the query: dense-only, after every lesson in the fused order
    for (let j = 0; j < 2; j++) out.push({ file: file(), type: "note", text: `${words[8 + j]} note text ${j} other${j}`, theta: 1.0 + 0.1 * j, tag: `note${j + 1}` });
  }
  return out;
}

async function build() {
  const pkg = path.resolve(arg("pkg"));
  const dir = path.resolve(arg("dir"));
  const kind = arg("kind");
  fs.mkdirSync(path.join(dir, "ws", "corpus"), { recursive: true });
  process.env.NOX_DB_PATH = path.join(dir, "build.db");
  process.env.NOX_EMBEDDING_DIM = String(DIM);
  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const { getDb, closeDb } = await imp("db.js");
  const embed = await imp("embed.js");
  const db = getDb();
  embed.ensureVecTable(db);
  const today = new Date().toISOString().slice(0, 10);
  const ins = db.prepare(`INSERT INTO chunks (source_file, chunk_type, chunk_text, source_date, created_at, updated_at)
                          VALUES (?, ?, ?, ?, '2020-01-01 00:00:00', '2020-01-01 00:00:00')`);
  const tags = {};
  const chunks = chunksFor(kind);
  for (const c of chunks) {
    const id = Number(ins.run(`corpus/${c.file}.md`, c.type, c.text, c.recent ? today : null).lastInsertRowid);
    if (c.tag) tags[c.tag] = id;
    if (c.theta !== null) embed.upsertEmbedding(db, id, new Float32Array(unit(c.theta)));
  }
  db.pragma("wal_checkpoint(TRUNCATE)");
  await db.backup(path.join(dir, "snapshot.db"));
  closeDb();
  for (const ext of ["", "-wal", "-shm"]) fs.rmSync(path.join(dir, "build.db" + ext), { force: true });
  const order = [...new Set(chunks.map((c) => c.file))];
  fs.writeFileSync(path.join(dir, "question.json"), JSON.stringify({ store_key: `fixture-${kind}`, query: "alpha", order }));
  fs.writeFileSync(path.join(dir, "vector.json"), JSON.stringify({ query_vector: unit(0), provider_calls: [], leg_runs: [] }));
  fs.writeFileSync(path.join(dir, "fixture.json"), JSON.stringify({ kind, n_units: chunks.length, tags }));
}

function runArm(node, pkg, store, outDir, arm, extraEnv = {}, inject = null) {
  const fx = JSON.parse(fs.readFileSync(path.join(store, "fixture.json"), "utf8"));
  const env = { PATH: process.env.PATH, HOME: process.env.HOME ?? "/tmp", GEMINI_API_KEY: DUMMY_KEY, NOX_EMBEDDING_DIM: String(DIM), ...extraEnv };
  if (!["A0-notrace"].includes(arm)) env.NOX_SEARCH_TRACE = path.join(outDir, "trace.jsonl");
  const args = [path.join(HERE, "stage_d_arm.mjs"), "search", "--pkg", pkg, "--store", store, "--out", outDir, "--arm", arm,
    "--vector-from", path.join(store, "vector.json"), "--n-units", String(fx.n_units), "--fixture"];
  if (inject) args.push("--inject", inject);
  const r = spawnSync(node, args, { env, encoding: "utf8", timeout: 60000 });
  const res = fs.existsSync(path.join(outDir, "result.json")) ? JSON.parse(fs.readFileSync(path.join(outDir, "result.json"), "utf8")) : null;
  const tr = fs.existsSync(path.join(outDir, "trace.jsonl")) ? fs.readFileSync(path.join(outDir, "trace.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  const off = fs.existsSync(path.join(outDir, "offline.json")) ? JSON.parse(fs.readFileSync(path.join(outDir, "offline.json"), "utf8")) : null;
  return { status: r.status, stderr: (r.stderr ?? "").slice(-400), res, trace: tr[0] ?? null, offline: off };
}

async function run() {
  const pkg = path.resolve(arg("pkg"));
  const root = path.resolve(arg("root"));
  const node = arg("node", process.execPath);
  if (fs.existsSync(root) && fs.readdirSync(root).length) throw new Error(`root not empty: ${root}`);
  fs.mkdirSync(root, { recursive: true });
  const stores = {};
  for (const kind of ["main", "l3"]) {
    const d = path.join(root, `store-${kind}`);
    const b = spawnSync(node, [fileURLToPath(import.meta.url), "build", "--pkg", pkg, "--dir", d, "--kind", kind], { env: { PATH: process.env.PATH, HOME: process.env.HOME ?? "/tmp" }, encoding: "utf8" });
    if (b.status !== 0) throw new Error(`build ${kind} failed: ${b.stderr}`);
    stores[kind] = d;
  }
  const fxMain = JSON.parse(fs.readFileSync(path.join(stores.main, "fixture.json"), "utf8"));
  const fxL3 = JSON.parse(fs.readFileSync(path.join(stores.l3, "fixture.json"), "utf8"));
  const n = fxMain.n_units;
  const R = (store, name, arm, env = {}, inject = null) => runArm(node, pkg, store, path.join(root, name), arm, env, inject);
  const checks = [];
  const check = (name, ok, detail = {}) => checks.push({ name, ok: !!ok, ...detail });

  const a0 = R(stores.main, "main-A0", "A0");
  check("A0 fixture run valid", a0.status === 0 && a0.res?.state === "valid", { status: a0.status, stderr: a0.status ? a0.stderr : undefined });
  const layer = (t, L) => t?.dedupe?.layers?.find((l) => l.layer === L);

  // F1: a 21st FTS match enters.
  const f1 = R(stores.main, "main-F1", "F1", { NOX_FTS_CANDIDATES: String(n) });
  const a0Fts = a0.trace?.fts?.[0]?.returned ?? [];
  const f1Fts = f1.trace?.fts?.[0]?.returned ?? [];
  check("F1: default FTS list capped at 20", a0Fts.length === 20, { a0: a0Fts.length });
  check("F1: a 21st FTS match enters with NOX_FTS_CANDIDATES=n", f1.res?.state === "valid" && f1Fts.length > 20 && f1Fts.some((id) => !a0Fts.includes(id)), { f1: f1Fts.length });
  check("F1: opportunity counted offline before the cap", a0.offline?.opportunities?.f1?.opportunity === true && a0.offline.opportunities.f1.total_matches === f1Fts.length,
    { counted: a0.offline?.opportunities?.f1?.total_matches });

  // L1, L2, L4 on the main store: planted id dropped with the layer on, kept with it skipped.
  const bigIds = ["big1", "big2", "big3", "big4", "big5"].map((t) => fxMain.tags[t]);
  for (const [L, arm, planted] of [["L1", "D1", bigIds], ["L2", "D2", [fxMain.tags.dupA, fxMain.tags.dupB]], ["L4", "D4", bigIds]]) {
    const on = layer(a0.trace, L);
    const dropped = (on?.dropped ?? []).filter((d) => d.reason.startsWith(`${L}:`)).map((d) => d.id);
    const r = R(stores.main, `main-${arm}`, arm, { NOX_DEDUP_SKIP: L });
    const off = layer(r.trace, L);
    check(`${L}: a planted chunk is dropped by the layer`, dropped.length > 0 && dropped.every((id) => planted.includes(id)), { dropped });
    check(`${L}: the same chunk is kept when ${arm} skips the layer`, r.res?.state === "valid" && off?.skipped === true && dropped.length > 0 &&
      dropped.every((id) => off.output.includes(id)) && off.dropped.filter((d) => d.reason.startsWith(`${L}:`)).length === 0, { dropped });
  }
  // L3 on its own store: at limit n the layer can only bench and refill, i.e. reorder.
  const a0l3 = R(stores.l3, "l3-A0", "A0");
  const d3 = R(stores.l3, "l3-D3", "D3", { NOX_DEDUP_SKIP: "L3" });
  const l3on = layer(a0l3.trace, "L3");
  const l3off = layer(d3.trace, "L3");
  const n1 = fxL3.tags.note1;
  check("L3: planted note moved ahead of benched lessons with the layer on",
    a0l3.res?.state === "valid" && l3on && l3on.output.indexOf(n1) < l3on.input.indexOf(n1), { input_pos: l3on?.input.indexOf(n1), output_pos: l3on?.output.indexOf(n1) });
  check("L3: order kept when D3 skips it", d3.res?.state === "valid" && l3off?.skipped === true && JSON.stringify(l3off.output) === JSON.stringify(l3off.input));

  // W_SEM and k: package switches vs the offline recomputer, and the predicted inversion.
  for (const [arm, env, off] of [["fx-W2", { NOX_RRF_W_SEM: "2" }, "R-w2"], ["fx-K10", { NOX_RRF_K: "10" }, "R-k10"]]) {
    const r = R(stores.main, `main-${arm}`, arm, env);
    const pkgFinal = r.res?.units?.map((u) => [u.unit_id, u.score, u.match_type]) ?? null;
    const offFinal = a0.offline?.arms?.[off]?.map((u) => [u.unit_id, u.score, u.match_type]) ?? null;
    check(`${off}: recomputer equals the package with ${Object.keys(env)[0]}`, r.res?.state === "valid" && JSON.stringify(pkgFinal) === JSON.stringify(offFinal));
    check(`${off}: fused order inverted relative to A0`, JSON.stringify(r.trace?.fusion?.order) !== JSON.stringify(a0.trace?.fusion?.order));
  }
  check("offline parity on the fixture (A0-recomputed == A0)", JSON.stringify(a0.offline?.arms?.["A0-recomputed"]) === JSON.stringify(a0.res?.units));
  const fusedTies = (() => { const s = a0.trace?.fusion?.keys?.map((k) => k.fused) ?? []; return s.some((x, i) => i > 0 && x === s[i - 1]); })();
  check("fixture fusion contains an RRF tie (first-insertion order exercised)", fusedTies);

  // NEG: a boost active in the fixture changes with NEG's switches.
  const neg = R(stores.main, "main-NEG", "NEG", {
    NOX_DISABLE_TYPE_BOOST: "1", NOX_DISABLE_TIER_BOOST: "1", NOX_DISABLE_SOURCE_TYPE_BOOST: "1",
    NOX_DISABLE_SECTION_BOOST: "1", NOX_DISABLE_RECENCY_BOOST: "1", NOX_SALIENCE_MODE: "off",
  });
  const bid = fxMain.tags.boosted;
  const sc = (t, leg) => (leg === "fts" ? t?.fts?.[0]?.candidates : t?.dense?.candidates)?.find((c) => c.id === bid)?.score;
  check("NEG: boosted chunk's FTS score changes", neg.res?.state === "valid" && sc(a0.trace, "fts") !== undefined && sc(a0.trace, "fts") !== sc(neg.trace, "fts"),
    { a0: sc(a0.trace, "fts"), neg: sc(neg.trace, "fts") });
  check("NEG: boosted chunk's dense score changes", sc(a0.trace, "dense") !== sc(neg.trace, "dense"), { a0: sc(a0.trace, "dense"), neg: sc(neg.trace, "dense") });

  // Injected errors become recorded states, never a valid list.
  for (const [inj, leg, want] of [["prepare_throws", "fts", "sql_error"], ["all_throws", "fts", "sql_error"], ["empty_vec", "dense", "fallback"], ["embed_fail", "dense", "fallback"]]) {
    const r = R(stores.main, `main-inject-${inj}`, "A0", {}, inj);
    check(`injection ${inj}: ${leg} leg recorded as ${want}, attempt not valid`,
      r.status === 4 && r.res?.state === "technical_failure" && (r.res?.units?.length ?? 1) === 0 && r.res?.legs?.[leg] === want, { status: r.status, legs: r.res?.legs });
  }
  // Network: an unexpected request is refused by the interceptor (covered by embed_fail above) and the
  // driver refuses a real-looking key.
  const bad = spawnSync(node, [path.join(HERE, "stage_d_arm.mjs"), "search", "--pkg", pkg, "--store", stores.main, "--out", path.join(root, "main-badkey"), "--arm", "A0",
    "--vector-from", path.join(stores.main, "vector.json"), "--n-units", String(n), "--fixture"],
  { env: { PATH: process.env.PATH, GEMINI_API_KEY: "AIza-real-looking", NOX_EMBEDDING_DIM: String(DIM), NOX_SEARCH_TRACE: path.join(root, "main-badkey", "trace.jsonl") }, encoding: "utf8" });
  check("environment: a non-dummy key is refused", bad.status === 2);

  const ok = checks.every((c) => c.ok);
  console.log(JSON.stringify({ ok, n_checks: checks.length, failed: checks.filter((c) => !c.ok).map((c) => c.name), checks }, null, 1));
  process.exit(ok ? 0 : 1);
}

if (argv[0] === "build") await build();
else if (argv[0] === "run") await run();
else { console.error("usage: fixtures_d.mjs run|build ..."); process.exit(2); }
