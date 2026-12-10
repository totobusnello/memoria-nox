#!/usr/bin/env node
// Batch redaction of the BEAM confirmation study (PROTOCOL.md §12 Amendment 1): applies the pinned package's
// own privacy filter (`redact()` of dist/privacy/filter.js, the function ingest.js calls before chunking) and
// its sanitizeUtf8 (the step before it) to a JSON array of strings read from stdin. Prints a JSON array of
// {text, count, kinds, utf8_changed}: the redacted text, the number of replacements, the pattern kinds that
// fired and whether sanitizeUtf8 would change the input. No provider, no database.
//
//   node redact_batch.mjs <pkg dir>  < strings.json  > results.json
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const pkg = path.resolve(process.argv[2]);
process.env.NOX_DB_PATH = path.join(fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "redact-")), "never-opened.db");
const { redact } = await import(pathToFileURL(path.join(pkg, "dist", "privacy", "filter.js")).href);
const src = fs.readFileSync(path.join(pkg, "dist", "ingest.js"), "utf8");
const m = src.match(/function sanitizeUtf8\(text\) \{[\s\S]*?\n\}\n/);
if (!m) { console.error("sanitizeUtf8 not found in the package"); process.exit(2); }
const sanitizeUtf8 = new Function(`${m[0]}; return sanitizeUtf8;`)(); // eslint-disable-line no-new-func

const input = JSON.parse(fs.readFileSync(0, "utf8"));
if (!Array.isArray(input) || input.some((s) => typeof s !== "string")) { console.error("stdin must be a JSON array of strings"); process.exit(2); }
const out = input.map((s) => {
  const r = redact(s);
  return { text: r.text, count: r.redactionCount, kinds: r.kinds, utf8_changed: sanitizeUtf8(s) !== s };
});
process.stdout.write(JSON.stringify(out));
