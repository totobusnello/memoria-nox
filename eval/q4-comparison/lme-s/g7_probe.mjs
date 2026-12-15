#!/usr/bin/env node
// G7 (S) probe of the nox-mem embedder path (PROTOCOL.md §4): embeds each text of --texts with the
// package's own embedDocument (its preparation included: the cut at EMBED_MAX_CHARS) and records, per
// text, the text the request actually carried, the vector or the error. Every provider call reserves
// in the ledger named by LME_LEDGER first (ledger.mjs).
//
//   g7_probe.mjs --pkg <node_modules/nox-mem> --texts texts.json --out out.json
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { pathToFileURL } from "node:url";
import { LedgerRefusal, openLedger } from "./ledger.mjs";

const argv = process.argv.slice(2);
const arg = (n) => {
  const i = argv.indexOf(`--${n}`);
  return i >= 0 ? argv[i + 1] : undefined;
};
const die = (msg) => {
  console.error(`[g7_probe] ${msg}`);
  process.exit(2);
};
for (const k of Object.keys(process.env)) if (k.startsWith("NOX_")) die(`forbidden environment variable set: ${k}`);
const pkg = path.resolve(arg("pkg") ?? die("--pkg required"));
const texts = JSON.parse(fs.readFileSync(arg("texts") ?? die("--texts required"), "utf8"));
let ledger;
try {
  ledger = openLedger(process.env.LME_LEDGER || null, { arm: process.env.LME_ARM ?? null, store_key: null, phase: process.env.LME_PHASE ?? null });
} catch (e) {
  die(e.message);
}

const sent = [];
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => {
  const body = typeof init?.body === "string" ? init.body : "";
  if (ledger) {
    try {
      ledger.reserve("embed", body);
    } catch (e) {
      if (e instanceof LedgerRefusal) die(e.message);
      throw e;
    }
  }
  let text = null;
  try {
    text = JSON.parse(body)?.content?.parts?.[0]?.text ?? null;
  } catch {}
  sent.push(text);
  return realFetch(url, init);
};

const { embedDocument, EMBED_MAX_CHARS } = await import(pathToFileURL(path.join(pkg, "dist", "embed.js")).href);
const out = [];
for (const t of texts) {
  const before = sent.length;
  const rec = { chars: t.length };
  try {
    rec.vector = Array.from(await embedDocument(t));
  } catch (e) {
    rec.error = String(e?.message ?? e).slice(0, 300);
  }
  const s = sent.slice(before).filter((x) => x !== null);
  rec.sent_chars = s.length ? s[s.length - 1].length : null;
  rec.sent_sha256 = s.length ? crypto.createHash("sha256").update(s[s.length - 1]).digest("hex") : null;
  rec.sent_text = s.length ? s[s.length - 1] : null;
  rec.requests = s.length;
  out.push(rec);
}
fs.writeFileSync(arg("out") ?? die("--out required"), JSON.stringify({ path: "nox-mem", embed_max_chars: EMBED_MAX_CHARS, results: out }));
