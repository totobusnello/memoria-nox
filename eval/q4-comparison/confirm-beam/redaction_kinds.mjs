// Redaction census of the BEAM confirmation study: applies nox-mem's own privacy filter (redact) to every C
// store file under ROOT (prepare.py output) and prints the number of files redacted and the counts by pattern
// kind and part. Kinds and counts only; no text.  node redaction_kinds.mjs <pkg> <root>
import fs from "node:fs"; import path from "node:path"; import { pathToFileURL } from "node:url";
const pkg = process.argv[2], root = process.argv[3];
process.env.NOX_DB_PATH = path.join(root, "never-opened.db");
const { redact } = await import(pathToFileURL(path.join(pkg, "dist/privacy/filter.js")).href);
const idx = JSON.parse(fs.readFileSync(path.join(root, "index.json"), "utf8"));
const kinds = {}; let files = 0;
for (const [ck, e] of Object.entries(idx)) {
  const sk = e.stores.C; const meta = JSON.parse(fs.readFileSync(path.join(root, "stores", sk, "store.json"), "utf8"));
  for (const k of meta.order) { const r = redact(fs.readFileSync(path.join(root, "stores", sk, "ws/corpus", k + ".md"), "utf8")); if (r.redactionCount) { files++; const key = e.part + "|" + r.kinds.join("+"); kinds[key] = (kinds[key] ?? 0) + r.redactionCount; } }
}
console.log(JSON.stringify({ files, kinds }));
