#!/usr/bin/env node
// Local payload measurement of the BEAM confirmation study (PROTOCOL.md §7: "the payloads actually sent are
// measured locally per arm (B, C) and split before any reservation"). No provider, no database: for every
// file of every store under ROOT/stores it applies the package's own preparation (sanitizeUtf8 -> redact ->
// chunkMarkdown) and counts what the ingest would embed (each chunk's text up to EMBED_MAX_CHARS).
//
//   node measure_payload.mjs --pkg P --root ROOT --out FILE
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const arg = (n) => argv[argv.indexOf(`--${n}`) + 1];
const pkg = path.resolve(arg("pkg"));
const root = path.resolve(arg("root"));
process.env.NOX_DB_PATH = path.join(root, "never-opened.db");
const imp = (rel) => import(pathToFileURL(path.join(pkg, "dist", rel)).href);
const { chunkMarkdown } = await imp("ingest.js");
const { redact } = await imp("privacy/filter.js");
const { EMBED_MAX_CHARS } = await imp("embed.js");
const src = fs.readFileSync(path.join(pkg, "dist", "ingest.js"), "utf8");
const sanitize = new Function(`${src.match(/function sanitizeUtf8\(text\) \{[\s\S]*?\n\}\n/)[0]}; return sanitizeUtf8;`)(); // eslint-disable-line no-new-func

const out = {};
for (const sk of fs.readdirSync(path.join(root, "stores")).sort()) {
  const d = path.join(root, "stores", sk);
  const meta = JSON.parse(fs.readFileSync(path.join(d, "store.json"), "utf8"));
  const r = { arm_store: meta.arm_store, files: 0, chunks: 0, text_chars: 0, embed_chars: 0, tokens_ceil: 0, file_chars: 0,
    over_inline_cap_files: 0, over_inline_cap_chunks: 0, redactions: 0, redacted_files: 0, sanitize_changed_files: 0, chunk_hist: {} };
  for (const key of meta.order) {
    const raw = fs.readFileSync(path.join(d, "ws", "corpus", `${key}.md`), "utf8");
    const san = sanitize(raw);
    const red = redact(san);
    const chunks = chunkMarkdown(red.text);
    r.files += 1;
    r.file_chars += raw.length;
    r.chunks += chunks.length;
    r.redactions += red.redactionCount;
    if (red.redactionCount) r.redacted_files += 1;
    if (san !== raw) r.sanitize_changed_files += 1;
    const b = chunks.length > 20 ? ">20" : String(chunks.length);
    r.chunk_hist[b] = (r.chunk_hist[b] ?? 0) + 1;
    if (chunks.length > 20) { r.over_inline_cap_files += 1; r.over_inline_cap_chunks += chunks.length - 20; }
    for (const c of chunks) {
      const e = Math.min(c.length, EMBED_MAX_CHARS);
      r.text_chars += c.length;
      r.embed_chars += e;
      r.tokens_ceil += Math.ceil(e / 4);
    }
  }
  out[sk] = r;
}
fs.writeFileSync(path.resolve(arg("out")), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ stores: Object.keys(out).length }));
