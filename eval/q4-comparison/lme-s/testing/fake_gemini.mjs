// TEST ONLY. Loaded with `node --import ./testing/fake_gemini.mjs` before a driver, it replaces
// globalThis.fetch for Gemini URLs with deterministic answers, so the drivers' valid paths can be
// tested without a paid call. A real run never loads it; the drivers record every provider call and
// the run's G1 checks that the calls went to the real host (no `fake` field in the responses).
//
// FAKE_GEMINI selects the behaviour: "ok" (default), "query_embed_500" (query embedding fails),
// "expand_500" (expansion call fails).
import crypto from "node:crypto";

const DIM = 3072;
const mode = process.env.FAKE_GEMINI ?? "ok";
const realFetch = globalThis.fetch;

function vector(text) {
  // Deterministic pseudo-embedding: sha256 chain -> floats in [-1, 1], unit-normalised.
  const out = new Float64Array(DIM);
  let seed = crypto.createHash("sha256").update(text).digest();
  for (let i = 0; i < DIM; i += 8) {
    seed = crypto.createHash("sha256").update(seed).digest();
    for (let j = 0; j < 8 && i + j < DIM; j++) out[i + j] = seed.readInt32BE(j * 4) / 2 ** 31;
  }
  const n = Math.hypot(...out);
  return Array.from(out, (x) => x / n);
}

const json = (obj, status = 200) =>
  new Response(JSON.stringify({ ...obj, fake: true }), { status, headers: { "Content-Type": "application/json" } });

globalThis.fetch = async (url, init) => {
  const u = String(url);
  let host = "";
  try {
    host = new URL(u).hostname;
  } catch {
    return realFetch(url, init);
  }
  if (host !== "generativelanguage.googleapis.com") return realFetch(url, init);
  const body = init?.body ? JSON.parse(init.body) : {};
  if (u.includes(":batchEmbedContents")) {
    return json({ embeddings: body.requests.map((r) => ({ values: vector(r.content.parts[0].text) })) });
  }
  if (u.includes(":embedContent")) {
    if (mode === "query_embed_500" && body.taskType === "RETRIEVAL_QUERY") return json({ error: "fake 500" }, 500);
    return json({ embedding: { values: vector(body.content.parts[0].text) } });
  }
  if (u.includes(":generateContent")) {
    if (mode === "expand_500") return json({ error: "fake 500" }, 500);
    const text = JSON.stringify({ technical: "assistant recommendation history", paraphrase: "what did the assistant suggest before" });
    return json({ candidates: [{ content: { parts: [{ text }] } }] });
  }
  return json({ error: `fake: unhandled ${u}` }, 404);
};
