// Spending cap of the LongMemEval_S study (PROTOCOL.md §4 G9), Node side. Same directory format and
// arithmetic as ledger.py (integer nano-USD; total.json rewritten atomically under a mkdir lock;
// ledger.jsonl append-only). A refusal throws LedgerRefusal; the caller turns it into exit 2.
import fs from "node:fs";
import path from "node:path";

export const PRICE = { embed: 150, genIn: 100, genOut: 400, margin: 1.2, genMaxOut: 65536 }; // nano-USD per token
export class LedgerRefusal extends Error {}

// Characters of the text the request sends (every string under a "text" key of a JSON body, e.g.
// content.parts[].text and requests[].content.parts[].text); the whole body when it is not JSON.
export function textChars(body) {
  let j;
  try {
    j = JSON.parse(body);
  } catch {
    return body.length;
  }
  let n = 0;
  const walk = (o) => {
    if (Array.isArray(o)) o.forEach(walk);
    else if (o && typeof o === "object") for (const [k, v] of Object.entries(o)) typeof v === "string" && k === "text" ? (n += v.length) : walk(v);
  };
  walk(j);
  return n;
}

const sleepMs = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

export function openLedger(dir, tag = {}) {
  if (!dir) return null;
  if (!fs.existsSync(path.join(dir, "total.json"))) throw new LedgerRefusal(`G9: ledger not initialised: ${dir}`);
  function commit(delta, line, refuseOverCap) {
    const lock = path.join(dir, "lock");
    const t0 = Date.now();
    for (;;) {
      try {
        fs.mkdirSync(lock);
        break;
      } catch (e) {
        if (e.code !== "EEXIST") throw e;
        if (Date.now() - t0 > 30000) throw new LedgerRefusal(`G9: ledger lock held for over 30 s: ${lock}`);
        sleepMs(2);
      }
    }
    try {
      const tot = JSON.parse(fs.readFileSync(path.join(dir, "total.json"), "utf8"));
      const next = tot.committed_nusd + delta;
      if (refuseOverCap && next > tot.cap_nusd) {
        throw new LedgerRefusal(
          `G9: reserving ${(delta / 1e9).toFixed(6)} USD would take the total to ${(next / 1e9).toFixed(6)} USD, over the cap of ${(tot.cap_nusd / 1e9).toFixed(2)}`,
        );
      }
      tot.committed_nusd = next;
      if (line.op === "reserve") {
        tot.reservations += 1;
        line.id = tot.reservations;
      }
      const sorted = Object.fromEntries(Object.entries(line).sort(([x], [y]) => (x < y ? -1 : 1)));
      fs.appendFileSync(path.join(dir, "ledger.jsonl"), JSON.stringify(sorted) + "\n");
      const tmp = path.join(dir, `total.json.${process.pid}`);
      fs.writeFileSync(tmp, JSON.stringify(tot) + "\n");
      fs.renameSync(tmp, path.join(dir, "total.json"));
      return line.id ?? null;
    } finally {
      fs.rmdirSync(lock);
    }
  }
  return {
    reserve(kind, body) {
      const tokens = Math.ceil(textChars(body) / 4);
      let nusd;
      if (kind === "generate") {
        let maxOut = PRICE.genMaxOut;
        try {
          maxOut = JSON.parse(body)?.generationConfig?.maxOutputTokens ?? PRICE.genMaxOut;
        } catch {}
        nusd = Math.ceil((tokens * PRICE.genIn + maxOut * PRICE.genOut) * PRICE.margin);
      } else {
        nusd = Math.ceil(tokens * PRICE.embed * PRICE.margin);
      }
      const id = commit(nusd, { op: "reserve", kind, nusd, chars: textChars(body), t: Date.now() / 1000, pid: process.pid, ...tag }, true);
      return { id, nusd };
    },
    reconcile(reservation, usage) {
      const out = (usage.candidatesTokenCount ?? 0) + (usage.thoughtsTokenCount ?? 0);
      const actual = (usage.promptTokenCount ?? 0) * PRICE.genIn + out * PRICE.genOut;
      commit(actual - reservation.nusd, { op: "reconcile", ref: reservation.id, nusd: actual, delta: actual - reservation.nusd, t: Date.now() / 1000, ...tag }, false);
      return actual;
    },
  };
}
