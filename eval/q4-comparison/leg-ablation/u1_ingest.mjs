// U1 ingest of the leg-ablation study (PROTOCOL.md §4 unit arms, §6 U ingest, §7). Called by
// `stage_d_arm.mjs ingest-u1 --pkg P --store DIR`. Same as ../lme-s/noxmem_arm.mjs ingest (G1, G3, G4,
// snapshot with the SQLite backup API), over one file per turn, with nox-mem 3.11.5 defaults and every
// provider call reserved first in the ledger named by LME_LEDGER (ledger.mjs, reserving; a refusal = exit 2).
// Measures characters, calls, retries and time; writes DIR/ingest-report.json.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const DIM = 3072;
const ALLOWED = new Set(["NOX_DB_PATH"]);

export async function ingestU1({ arg, die, EXIT, sha256, inventory, identity, tableExists }) {
  for (const k of Object.keys(process.env)) {
    if (k.startsWith("NOX_") && !ALLOWED.has(k)) die(EXIT.integrity, `forbidden environment variable set: ${k}`);
  }
  const here = path.dirname(fileURLToPath(import.meta.url));
  const { LedgerRefusal, openLedger, textChars } = await import(pathToFileURL(path.join(here, "..", "lme-s", "ledger.mjs")).href);
  const pkg = path.resolve(arg("pkg") ?? die(EXIT.integrity, "--pkg required"));
  const store = path.resolve(arg("store") ?? die(EXIT.integrity, "--store required"));
  const ws = path.join(store, "ws");
  const question = JSON.parse(fs.readFileSync(path.join(store, "question.json"), "utf8"));
  const pkgVersion = JSON.parse(fs.readFileSync(path.join(pkg, "package.json"), "utf8")).version;
  if (pkgVersion !== "3.11.5") die(EXIT.integrity, `U1 needs nox-mem 3.11.5, got ${pkgVersion}`);
  if (!process.env.GEMINI_API_KEY || process.env.GEMINI_API_KEY === "offline-replay-no-network") die(EXIT.integrity, "U1 ingest needs the provider key in the process environment");
  const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);

  let ledger;
  try {
    ledger = openLedger(process.env.LME_LEDGER || null, { arm: "U1", store_key: question.store_key, phase: process.env.LME_PHASE ?? null });
  } catch (e) {
    die(EXIT.integrity, e.message);
  }
  if (!ledger) die(EXIT.integrity, "U1 ingest needs a ledger (LME_LEDGER)");
  const guarded = (fn) => {
    try {
      return fn();
    } catch (e) {
      if (e instanceof LedgerRefusal) die(EXIT.integrity, e.message);
      throw e;
    }
  };

  const calls = [];
  const realFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    const host = new URL(u).hostname;
    const kind = u.includes(":batchEmbedContents") ? "embed_batch" : u.includes(":embedContent") ? "embed" : u.includes(":generateContent") ? "generate" : "other";
    if (kind !== "embed") die(EXIT.integrity, `U1: unexpected provider call ${kind} to ${host}`);
    const body = typeof init?.body === "string" ? init.body : die(EXIT.integrity, "U1: provider call with a body that cannot be sized");
    if (!body.includes("RETRIEVAL_DOCUMENT")) die(EXIT.integrity, "U1: an ingest embedding that is not RETRIEVAL_DOCUMENT");
    const rec = { t0: Date.now(), chars: textChars(body), req_chars: body.length, status: null, error: null };
    calls.push(rec);
    rec.reservation = guarded(() => ledger.reserve("embed", body));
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

  const dbPath = path.join(store, "nox.db");
  if (fs.existsSync(dbPath) || fs.existsSync(path.join(store, "snapshot.db"))) die(EXIT.integrity, `store already ingested: ${store}`);
  process.env.NOX_DB_PATH = dbPath;
  process.env.OPENCLAW_WORKSPACE = ws;
  const t0 = Date.now();
  const { getDb, closeDb, DB_PATH } = await imp("db.js");
  if (path.resolve(DB_PATH) !== dbPath) die(EXIT.integrity, `package resolved DB_PATH ${DB_PATH}, expected ${dbPath}`);
  const { ingestFile, chunkMarkdown } = await imp("ingest.js");
  const { redact } = await imp("privacy/filter.js");
  const src = fs.readFileSync(path.join(pkg, "dist", "ingest.js"), "utf8");
  const m = src.match(/function sanitizeUtf8\(text\) \{[\s\S]*?\n\}\n/);
  if (!m) die(EXIT.integrity, "sanitizeUtf8 not found in the package");
  // eslint-disable-next-line no-new-func
  const sanitize = new Function(`${m[0]}; return sanitizeUtf8;`)();
  const norm = (s) => s.replace(/\s+/g, " ").trim();
  const db = getDb();

  const perFile = {};
  for (const key of question.order) {
    const file = path.join(ws, "corpus", `${key}.md`);
    const r = await ingestFile(file);
    const raw = fs.readFileSync(file, "utf8");
    const red = redact(sanitize(raw));
    perFile[key] = { expected: chunkMarkdown(red.text), redactions: red.redactionCount, inserted: r?.inserted?.length ?? null };
  }
  const ingestMs = Date.now() - t0;

  const errors = [];
  const g1 = db.prepare("SELECT count(*) AS n, sum(source_date IS NULL) AS null_date, sum(chunk_type = 'other') AS other FROM chunks").get();
  if (g1.n === 0 || g1.null_date !== g1.n || g1.other !== g1.n) errors.push(`G1: chunks ${g1.n}, source_date NULL ${g1.null_date}, type other ${g1.other}`);
  const g3 = [];
  const hasVec = tableExists(db, "vec_chunk_map") && tableExists(db, "vec_chunks");
  const getVec = hasVec ? db.prepare("SELECT v.embedding AS e FROM vec_chunk_map m JOIN vec_chunks v ON v.rowid = m.vec_rowid WHERE m.chunk_id = ?") : null;
  const chunksPerFile = {};
  const seen = new Set();
  for (const key of question.order) {
    const rows = db.prepare("SELECT id, chunk_text FROM chunks WHERE source_file = ? ORDER BY id").all(`corpus/${key}.md`);
    seen.add(`corpus/${key}.md`);
    chunksPerFile[key] = rows.length;
    const exp = perFile[key].expected.map((c) => norm(typeof c === "string" ? c : c.text ?? c.chunk_text ?? ""));
    const got = rows.map((r) => norm(r.chunk_text));
    perFile[key].expected_chunks = exp.length;
    perFile[key].expected_sha256 = sha256(JSON.stringify(exp));
    if (JSON.stringify(exp) !== JSON.stringify(got)) g3.push(`${key}: chunk texts differ (expected ${exp.length}, stored ${got.length})`);
    if (rows.length > 20) perFile[key].over_inline_cap = true;
    for (const r of rows) {
      const v = getVec ? getVec.get(r.id) : null;
      if (!v) { g3.push(`${key}: chunk ${r.id} has no vector`); continue; }
      const f = new Float32Array(v.e.buffer, v.e.byteOffset, v.e.byteLength / 4);
      if (f.length !== DIM || !f.every(Number.isFinite)) g3.push(`${key}: chunk ${r.id} vector dim ${f.length} or non-finite`);
    }
    delete perFile[key].expected;
  }
  const stray = db.prepare("SELECT DISTINCT source_file FROM chunks").all().map((r) => r.source_file).filter((s) => !seen.has(s));
  if (stray.length) errors.push(`G4: chunks from files outside this question: ${stray.length}`);

  db.pragma("wal_checkpoint(TRUNCATE)");
  const ident = identity(db);
  await db.backup(path.join(store, "snapshot.db"));
  closeDb();
  const snapshotSha = sha256(fs.readFileSync(path.join(store, "snapshot.db")));

  const retries = calls.filter((c, i) => i > 0 && c.req_chars === calls[i - 1].req_chars && calls[i - 1].status !== 200).length;
  const report = {
    store_key: question.store_key, package_version: pkgVersion, package_inventory: inventory(pkg),
    chunks: g1.n, files: question.order.length, chunks_per_file: chunksPerFile, per_file: perFile, identity: ident,
    snapshot_sha256: snapshotSha,
    measure: {
      ingest_ms: ingestMs, calls: calls.length, calls_ok: calls.filter((c) => c.status === 200).length,
      calls_429: calls.filter((c) => c.status === 429).length, calls_5xx: calls.filter((c) => c.status >= 500).length,
      calls_error: calls.filter((c) => c.error).length, retries,
      text_chars: calls.reduce((a, c) => a + c.chars, 0), req_chars: calls.reduce((a, c) => a + c.req_chars, 0),
      reserved_nusd: calls.reduce((a, c) => a + (c.reservation?.nusd ?? 0), 0),
      call_ms_median: (() => { const s = calls.map((c) => c.ms ?? 0).sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null; })(),
    },
    errors, g3,
  };
  fs.writeFileSync(path.join(store, "ingest-report.json"), JSON.stringify(report, null, 1));
  if (errors.length) die(EXIT.integrity, errors.join("; "));
  if (g3.length) die(EXIT.g3, `G3 shortfall: ${g3.slice(0, 5).join("; ")}${g3.length > 5 ? ` (+${g3.length - 5})` : ""}`);
  console.log(JSON.stringify({ store_key: question.store_key, chunks: g1.n, files: question.order.length, ok: true }));
}
