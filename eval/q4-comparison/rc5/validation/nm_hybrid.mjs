// node nm_hybrid.mjs <dist dir> <queries.json>
// -> {"rankings": {"<qid>": [chunk ids, top 10]}, "chunks": {"<chunk id>": "<text>"}}
// searchHybrid of the given nox-mem build, top 10, trackAccess = false. NOX_DB_PATH,
// OPENCLAW_WORKSPACE, HOME and the search switches come from the caller.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [dist, qfile] = process.argv.slice(2);
const mod = (p) => import(pathToFileURL(join(dist, p)).href);
const { searchHybrid } = await mod("search.js");
const { getDb, closeDb } = await mod("db.js");
const queries = JSON.parse(readFileSync(qfile, "utf8"));
const rankings = {};
for (const q of queries) {
  const res = await searchHybrid(q.text, 10, false, undefined, { surface: "eval" });
  rankings[q.id] = res.slice(0, 10).map((r) => r.id);
}
const chunks = Object.fromEntries(getDb().prepare("SELECT id, chunk_text FROM chunks").all().map((r) => [r.id, r.chunk_text]));
closeDb();
process.stdout.write(JSON.stringify({ rankings, chunks }) + "\n");
