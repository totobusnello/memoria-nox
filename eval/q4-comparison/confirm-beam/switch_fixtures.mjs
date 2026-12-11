#!/usr/bin/env node
// Switch fixtures of the BEAM confirmation study (PROTOCOL.md §6 "switch fixtures"; §6 "frozen before the
// smoke": the C-dense planted candidate). They run beam_arm.mjs search --fixture on a synthetic store built
// with nox-mem 3.11.6's own schema, a deterministic 8-d embedding space and the offline interceptor.
//
//   run --pkg <node_modules/nox-mem> --root <empty dir>
//       Prints one JSON report; exit 0 only if every check passes:
//       k10      planted pair: A (FTS rank 0, no vector) vs B (rank >= 11 in both legs): B above A at k = 60,
//                A above B at k = 10; every contribution equals w / (k + rank + 1)
//       fusion   two chunks of one file sharing their first 50 characters: one fusion key (2 merged ids)
//                by default, two keys with NOX_FUSION_KEY=id
//       wfts0    NOX_RRF_W_FTS=0: every FTS contribution has weight 0; the lexical-only planted candidate
//                has fused score 0 and, if it is on the final list, is below every positive-score unit
//       parity   trace on = trace off (same final ids) for every arm
//   build --pkg P --dir D    (child: one store per process)
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DIM = 8;
const DUMMY = "offline-replay-no-network";
const argv = process.argv.slice(2);
const arg = (n, d) => (argv.indexOf(`--${n}`) >= 0 ? argv[argv.indexOf(`--${n}`) + 1] : d);
const sha256 = (x) => crypto.createHash("sha256").update(x).digest("hex");
const unit = (t) => { const v = new Array(DIM).fill(0); v[0] = Math.cos(t); v[1] = Math.sin(t); return v; };

function plan() {
  const out = [];
  let f = 0;
  const file = () => `f${String(++f).padStart(11, "0")}`;
  // A: lexical only (no vector), strongest BM25 for "alpha"
  out.push({ file: file(), text: "alpha ".repeat(30) + "planted lexical only", theta: null, tag: "A" });
  // 14 fillers with decreasing "alpha" density, all closer to the query vector than B
  for (let i = 0; i < 14; i++) out.push({ file: file(), text: "alpha ".repeat(14 - i) + `filler${i} `.repeat(3) + "beta ".repeat(i), theta: 0.001 * (i + 1) });
  // B: one "alpha" in a long text, far in the dense list (rank >= 14 in both legs)
  out.push({ file: file(), text: "alpha " + "gamma delta epsilon ".repeat(40) + "planted both", theta: 0.4, tag: "B" });
  // a dense-only block so the dense list is long
  for (let i = 0; i < 10; i++) out.push({ file: file(), text: `zeta semantic only ${i}`, theta: 0.5 + 0.01 * i });
  // two chunks of one file sharing their first 50 characters, both lexical and dense
  const twin = file();
  const prefix = "alpha alpha twin prefix shared by two chunks of one file ";
  out.push({ file: twin, text: prefix + "first", theta: 0.0005, tag: "T1" });
  out.push({ file: twin, text: prefix + "second", theta: 0.0006, tag: "T2" });
  return out;
}

async function build() {
  const pkg = path.resolve(arg("pkg"));
  const dir = path.resolve(arg("dir"));
  fs.mkdirSync(path.join(dir, "ws", "corpus"), { recursive: true });
  process.env.NOX_DB_PATH = path.join(dir, "build.db");
  process.env.NOX_EMBEDDING_DIM = String(DIM);
  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
  const { getDb, closeDb } = await imp("db.js");
  const embed = await imp("embed.js");
  const { identity, inventory } = await import(pathToFileURL(path.join(HERE, "beam_arm.mjs")).href);
  const db = getDb();
  embed.ensureVecTable(db);
  const ins = db.prepare("INSERT INTO chunks (source_file, chunk_type, chunk_text, source_date, created_at, updated_at) VALUES (?, 'other', ?, NULL, '2020-01-01 00:00:00', '2020-01-01 00:00:00')");
  const tags = {};
  const chunks = plan();
  for (const c of chunks) {
    const id = Number(ins.run(`corpus/${c.file}.md`, c.text).lastInsertRowid);
    if (c.tag) tags[c.tag] = id;
    if (c.theta !== null) embed.upsertEmbedding(db, id, new Float32Array(unit(c.theta)));
  }
  db.pragma("wal_checkpoint(TRUNCATE)");
  const ident = identity(db);
  await db.backup(path.join(dir, "snapshot.db"));
  closeDb();
  for (const ext of ["", "-wal", "-shm"]) fs.rmSync(path.join(dir, "build.db" + ext), { force: true });
  const order = [...new Set(chunks.map((c) => c.file))];
  fs.writeFileSync(path.join(dir, "store.json"), JSON.stringify({ store_key: "fixture-switch", arm_store: "C", order }));
  fs.writeFileSync(path.join(dir, "ingest-report.json"), JSON.stringify({ identity: ident, snapshot_sha256: sha256(fs.readFileSync(path.join(dir, "snapshot.db"))), package_inventory: inventory(pkg) }));
  const body = JSON.stringify({ model: "models/gemini-embedding-001", content: { parts: [{ text: "alpha" }] }, taskType: "RETRIEVAL_QUERY" });
  const v = unit(0);
  fs.writeFileSync(path.join(dir, "vector.json"), JSON.stringify({ qkey: "fxq", request_body: body, request_body_sha256: sha256(body), vector: v, vector_sha256: sha256(Buffer.from(new Float64Array(v).buffer)) }));
  fs.writeFileSync(path.join(dir, "query.json"), JSON.stringify({ qkey: "fxq", query: "alpha" }));
  fs.writeFileSync(path.join(dir, "fixture.json"), JSON.stringify({ tags, n: chunks.length }));
}

function runArm(pkg, store, out, arm, trace = true) {
  const env = { PATH: process.env.PATH, HOME: process.env.HOME ?? "/tmp", GEMINI_API_KEY: DUMMY, NOX_EMBEDDING_DIM: String(DIM) };
  const spec = { "fx-default": {}, "fx-k10": { NOX_RRF_K: "10" }, "fx-id": { NOX_FUSION_KEY: "id" }, "fx-wfts0": { NOX_RRF_W_FTS: "0", NOX_FUSION_KEY: "id" } }[arm];
  Object.assign(env, spec);
  if (trace) env.NOX_SEARCH_TRACE = path.join(out, "trace.jsonl");
  const args = [path.join(HERE, "beam_arm.mjs"), "search", "--pkg", pkg, "--store", store, "--out", out, "--arm", arm,
    "--vector", path.join(store, "vector.json"), "--query", path.join(store, "query.json"), "--fixture"];
  if (!trace) args.push("--notrace");
  const r = spawnSync(process.execPath, args, { env, encoding: "utf8", timeout: 60000 });
  const res = fs.existsSync(path.join(out, "result.json")) ? JSON.parse(fs.readFileSync(path.join(out, "result.json"), "utf8")) : null;
  return { rc: r.status, stderr: (r.stderr || "").slice(-1500), res };
}

async function run() {
  const pkg = path.resolve(arg("pkg"));
  const root = path.resolve(arg("root"));
  fs.mkdirSync(root, { recursive: true });
  const store = path.join(root, "store");
  const b = spawnSync(process.execPath, [fileURLToPath(import.meta.url), "build", "--pkg", pkg, "--dir", store], { env: { PATH: process.env.PATH, HOME: process.env.HOME ?? "/tmp" }, encoding: "utf8" });
  if (b.status !== 0) { console.log(JSON.stringify({ pass: false, build: b.stderr.slice(-1500) })); process.exit(1); }
  const fx = JSON.parse(fs.readFileSync(path.join(store, "fixture.json"), "utf8"));
  const runs = {};
  for (const arm of ["fx-default", "fx-k10", "fx-id", "fx-wfts0"]) {
    runs[arm] = runArm(pkg, store, path.join(root, arm), arm, true);
    runs[`${arm}-notrace`] = runArm(pkg, store, path.join(root, `${arm}-notrace`), arm, false);
  }
  const checks = {};
  const fail = (k, msg) => { checks[k] = { pass: false, msg }; };
  for (const [k, r] of Object.entries(runs)) if (r.rc !== 0 || r.res?.state !== "valid") fail(`run:${k}`, r.stderr);
  const order = (arm) => runs[arm].res.trace_summary.fusion_keys.map((x) => x.representativeId);
  const keys = (arm) => runs[arm].res.trace_summary.fusion_keys;
  try {
    const pos = (arm, id) => order(arm).indexOf(id);
    const A = fx.tags.A, B = fx.tags.B;
    const kOk = pos("fx-default", B) < pos("fx-default", A) && pos("fx-k10", A) < pos("fx-k10", B) && pos("fx-k10", A) >= 0;
    const contribOk = keys("fx-k10").every((x) => x.contributions.every((c) => Math.abs(c.rrf - c.weight / (10 + c.rank + 1)) < 1e-12)) &&
      keys("fx-default").every((x) => x.contributions.every((c) => Math.abs(c.rrf - c.weight / (60 + c.rank + 1)) < 1e-12));
    checks.k10 = { pass: kOk && contribOk, default_rank: { A: pos("fx-default", A), B: pos("fx-default", B) }, k10_rank: { A: pos("fx-k10", A), B: pos("fx-k10", B) }, contributions_ok: contribOk };
    const tw = (arm) => keys(arm).filter((x) => x.mergedIds.includes(fx.tags.T1) || x.mergedIds.includes(fx.tags.T2));
    const defTw = tw("fx-default");
    const idTw = tw("fx-id");
    checks.fusion = { pass: defTw.length === 1 && defTw[0].mergedIds.length === 2 && idTw.length === 2 && idTw.every((x) => x.key === "id" && x.mergedIds.length === 1),
      default_keys: defTw.length, id_keys: idTw.length };
    const w = keys("fx-wfts0");
    const ftsZero = w.every((x) => x.contributions.every((c) => (c.list.startsWith("fts") ? c.weight === 0 && c.rrf === 0 : true)));
    const aKey = w.find((x) => x.mergedIds.includes(A));
    const finalUnits = runs["fx-wfts0"].res.units;
    const aIdx = finalUnits.findIndex((u) => u.id === A);
    const belowPositives = aIdx < 0 || finalUnits.slice(aIdx + 1).every((u) => u.score === 0) && finalUnits.slice(0, aIdx).every((u) => u.score > 0);
    checks.wfts0 = { pass: ftsZero && (!aKey || aKey.fused === 0) && belowPositives, fts_weights_zero: ftsZero, planted_fused: aKey?.fused ?? null,
      planted_on_final_list: aIdx >= 0, planted_final_rank: aIdx >= 0 ? aIdx + 1 : null };
    const parity = {};
    for (const arm of ["fx-default", "fx-k10", "fx-id", "fx-wfts0"]) parity[arm] = JSON.stringify(runs[arm].res.units.map((u) => u.id)) === JSON.stringify(runs[`${arm}-notrace`].res.units.map((u) => u.id));
    checks.parity = { pass: Object.values(parity).every(Boolean), ...parity };
  } catch (e) {
    fail("exception", String(e?.stack ?? e));
  }
  const pass = Object.values(checks).every((c) => c.pass);
  console.log(JSON.stringify({ pass, checks }, null, 1));
  process.exit(pass ? 0 : 1);
}

if (argv[0] === "build") await build();
else if (argv[0] === "run") await run();
