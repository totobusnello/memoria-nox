#!/usr/bin/env python3
"""F0-b need census viewer (PROTOCOL.md v2.3 §5, §8; Amendments 1 and 2 in §12). Standard library only.

    census.py batch --data-dir DIR --copy-to DIR2 [--n2-copies DIR3] [--arm-log DATA_DIR/shim-arm]

One weekly batch. Runs only in the owner's own interactive terminal (refuses when stdin or stdout is not a
terminal, or when CLAUDECODE, CLAUDE_CODE_SESSION_ID or CI is set), strips terminal control sequences from
every rendered string, clears the screen and the scrollback before each screen and at exit, and never
writes rendered text: every write is done by the separate exporter (`census_export.py`), which receives
session ids, enum labels and computed flags only.

Sample (§5): window sessions of the prospective owner stratum (§2.2), horizon closed, pilot sessions out;
a session enters when the first 4 bytes of HMAC-SHA256(census seed, session id), big-endian, are below
3,650,722,201. The seed is `census-seed.bin` in the data directory (0600, 32 bytes); its sha256 must equal
the one registered in PROTOCOL.md (§5, Amendment 1), read from the protocol next to this file.
The index decision is the PRIMARY one of Amendment 2 (§4): the session's first own edit or agent tool use
(Edit, Write, MultiEdit, NotebookEdit, Agent, Task), as the registered extractor's `Rules.index_kind` gives
it; a command or an MCP tool never is one here (the broad decision is an F0-a sensitivity reading only).
Per sampled session with an index decision (§4), three screens, each label locked before the next:
  1. the owner's messages up to the index decision (and the decision's kind) -> N1;
  2. the agent's earlier non-nox-mem tool calls with their results, the owner's messages and the agent's
     text, with every nox-mem call, nox-mem result and every agent text after the block replaced by ONE
     neutral block of fixed length; a session with no nox-mem call before the decision gets the same
     block at a position drawn by HMAC-SHA256(seed, "decoy|" + id) -> N3, N2b, X;
  3. reveal: the decision, whether and when the agent searched, the exposure, what nox-mem delivered -> Q.
Then N2 (existence): only from a dated copy of the nox-mem database taken before the session's start,
opened read-only (`--n2-copies`, files named as the `daily-main` snapshots); otherwise "not verifiable".
A sampled session without an index decision gets no screens: N1 = not_applicable_no_index.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import signal
import sqlite3
import stat
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import f0_extract  # noqa: E402
from f0_extract import (Rules, Session, UUID_RE, is_prompt, load_json, mtime_utc, parse_ts,  # noqa: E402
                        result_text, top_level_files)
from stage0_pilot import CLEAR, Screen, clean, home_rel, one_line, prompt_text, refuse_reason  # noqa: E402

EXPORTER = os.path.join(HERE, "census_export.py")
PROTOCOL = os.path.join(HERE, "PROTOCOL.md")
SEED_FILE = "census-seed.bin"
THRESHOLD = 3_650_722_201  # §5: floor(0.85 * 2^32)
SEED_SHA_RE = re.compile(r"census seed sha256\s+`([0-9a-f]{64})`")
COPY_RE = re.compile(r"^daily-main-main-([0-9]{14})-[0-9]+-[A-Za-z0-9]+\.db$")
PAGE_LINES = 34
PREVIEW = 700
FULL = 12000
BRT = timezone(timedelta(hours=-3))
BLOCK = ("░" * 18 + " BLOCO NEUTRO: pode esconder chamadas e resultados do nox-mem e o texto do agente que "
         "veio depois, ou pode não esconder nada " + "░" * 18)

KIND_PT = {"edit": "editar ou escrever arquivo", "agent": "lançar um agente"}  # the primary kinds (Amendment 2)
EXP_PT = {"verified": "recebido (texto esperado)", "other_digest": "recebido, mas outro texto",
          "absent": "ausente", "unknown": "desconhecido", "time_varying": "mudou ao longo da sessão",
          "no_index_decision": "sem decisão índice"}


class Refusal(Exception):
    """A precondition failed; the message is a fixed phrase, never source data."""


# ── seed, sample, order, decoy ───────────────────────────────────────────────────────────

def registered_seed_sha(protocol_path: str = PROTOCOL) -> str:
    with open(protocol_path, encoding="utf-8") as fh:
        found = set(SEED_SHA_RE.findall(fh.read()))
    if len(found) != 1:
        raise Refusal("census seed sha256 not registered exactly once in PROTOCOL.md")
    return found.pop()


def read_seed(data_dir: str, registered: str) -> bytes:
    path = os.path.join(data_dir, SEED_FILE)
    if not os.path.exists(path):
        raise Refusal("census seed missing")
    if os.stat(path).st_mode & 0o077:
        raise Refusal("census seed must be 0600")
    with open(path, "rb") as fh:
        seed = fh.read()
    if len(seed) != 32:
        raise Refusal("census seed malformed")
    if hashlib.sha256(seed).hexdigest() != registered:
        raise Refusal("census seed differs from the one registered in PROTOCOL.md")
    return seed


def in_sample(seed: bytes, sid: str) -> bool:
    """§5: first 4 bytes of HMAC-SHA256(census seed, session id), big-endian, below the threshold."""
    return int.from_bytes(hmac.new(seed, sid.encode("ascii"), hashlib.sha256).digest()[:4], "big") < THRESHOLD


def order_key(seed: bytes, sid: str) -> bytes:
    return hmac.new(seed, b"order|" + sid.encode("ascii"), hashlib.sha256).digest()


def decoy_slot(seed: bytes, sid: str, slots: int) -> int:
    d = hmac.new(seed, b"decoy|" + sid.encode("ascii"), hashlib.sha256).digest()
    return int.from_bytes(d[:4], "big") % max(1, slots)


# ── pool ─────────────────────────────────────────────────────────────────────────────────

def read_pilot(data_dir: str) -> set:
    path = os.path.join(data_dir, "pilot-ids.txt")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="ascii", errors="replace") as fh:
        ids = {line.strip() for line in fh if line.strip()}
    if not all(f0_extract.UUID_RE.match(i) for i in ids):
        raise Refusal("pilot-ids.txt: not a uuid line")
    return ids


def read_queue(data_dir: str) -> dict:
    path = os.path.join(data_dir, "census", "census-state.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="ascii") as fh:
        s = json.load(fh)
    if s.get("closed"):
        raise Refusal("census already closed")
    q = s.get("queue", {})
    if not all(f0_extract.UUID_RE.match(k) and v in ("pending", "revealed", "done") for k, v in q.items()):
        raise Refusal("census state: queue malformed")
    return q


def scan(projects_root: str, rules: Rules, expected: str, conns: dict, pilot: set, seed: bytes,
         now: datetime) -> tuple:
    """Eligible window sessions in the sample, horizon closed, on disk: {id: (paths, record)}; snapshot counts."""
    lo, hi = rules.periods["window"]
    groups = top_level_files(projects_root)
    snap = {"eligible_on_disk": 0, "in_sample_on_disk": 0, "pilot_excluded": 0, "horizon_open_in_sample": 0,
            "mcp_only_in_sample": 0}
    chosen = {}
    for stem, paths in sorted(groups.items()):
        if not any((mtime_utc(p) or lo - timedelta(days=1)) >= lo for p in paths):
            continue
        sess = Session(stem, paths, rules, expected, (conns.get(stem) or {}).get("conn", []), now)
        if sess.start is None or not (lo <= sess.start < hi):
            continue
        rec = sess.record("window")
        if rec["stratum"] != "owner":
            continue
        if stem in pilot:
            snap["pilot_excluded"] += 1
            continue
        if not rec["horizon_complete"]:
            snap["horizon_open_in_sample"] += int(in_sample(seed, stem))
            continue
        snap["eligible_on_disk"] += 1
        if in_sample(seed, stem):
            snap["in_sample_on_disk"] += 1
            chosen[stem] = (paths, rec)
    for sid, entry in conns.items():
        if sid not in groups and lo <= entry["first"] < hi and in_sample(seed, sid):
            snap["mcp_only_in_sample"] += 1
    return chosen, snap


def arm_of(events: list | None, sid: str, start: datetime | None = None, live_at: datetime | None = None) -> str:
    """§6 arm of one session from the shim's event log (`read_arm_log`); `not_live` when no log is read.
    L5 or L10 from the session's own events (both: contaminated); else `pre_live` when the shim logged it
    or the session started at or before the go-live instant (the shim's own rule: an older session gets no
    arm, and logs `pre_live` only if it reconnects); else `refused_trace`; else `no_log` (a new session with
    no log line, e.g. after `/clear`, §12 departure 2: unknown fidelity)."""
    if events is None:
        return "not_live"
    mine = [x for x in events if x["session"] == sid]
    arms = {x["arm"] for x in mine if x["arm"] in ("L5", "L10")}
    if len(arms) == 2:
        return "contaminated"
    if arms:
        return arms.pop()
    if any(x["event"] == "pre_live" for x in mine):
        return "pre_live"
    if start is not None and live_at is not None and start <= live_at:
        return "pre_live"
    if any(x["event"] == "refused_trace" for x in mine):
        return "refused_trace"
    return "no_log"


# The shim's arm log (`~/Claude/scripts/nox-mem-mcp-shim.mjs`, class ArmLog; PROTOCOL §6): a 0700 directory
# with ONE 0600 file per event, `<t without - and :>-<pid>-<6-digit seq>.json`, holding one JSON line with
# exactly the keys t, session, arm, event, limit (its `validArmLine`). In-flight writes are hidden
# `.<base>.tmp` files and are skipped; anything else in the directory refuses the batch.
ARM_FILE_RE = re.compile(r"^(\d{8}T\d{6}Z)-\d{1,10}-\d{6}\.json$")
ARM_TMP_RE = re.compile(r"^\.\d{8}T\d{6}Z-\d{1,10}-\d{6}\.tmp$")
ARM_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ARM_KEYS = ("arm", "event", "limit", "session", "t")
ARM_EVENT_ARMS = {"spawn": ("L5", "L10"), "default_injected": ("L10",), "default_l5": ("L5",),
                  "explicit_passthrough": ("L5", "L10"), "pre_live": ("none",), "refused_trace": ("none",)}
ARM_FILE_MAX = 512
ARM_DEPLOY = "limit-arm-deploy.json"


def read_arm_log(path: str | None) -> list | None:
    """Every event of the shim's log directory, as {session, arm, event}; None without `--arm-log`.
    Fail-closed: a missing or open directory, a file that is not the shim's (name, mode, size, one JSON
    line, keys, enums, patterns, the limit each event writes, the name's time equal to `t`) refuses."""
    if not path:
        return None
    try:
        st = os.lstat(path)
    except OSError:
        raise Refusal("arm log: --arm-log is not the shim's log directory")
    if not stat.S_ISDIR(st.st_mode) or st.st_mode & 0o077:
        raise Refusal("arm log: the directory must be a 0700 directory")
    out = []
    for name in sorted(os.listdir(path)):
        if ARM_TMP_RE.match(name):
            continue
        m = ARM_FILE_RE.match(name)
        if not m:
            raise Refusal("arm log: a file name outside the shim's pattern")
        full = os.path.join(path, name)
        fst = os.lstat(full)
        if not stat.S_ISREG(fst.st_mode) or fst.st_mode & 0o077 or fst.st_size > ARM_FILE_MAX:
            raise Refusal("arm log: a file that is not a 0600 event file")
        with open(full, "rb") as fh:
            raw = fh.read(ARM_FILE_MAX + 1)
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError:
            raise Refusal("arm log: a file that is not ASCII")
        if not text.endswith("\n") or "\n" in text[:-1]:
            raise Refusal("arm log: a file that is not exactly one line")
        try:
            x = json.loads(text)
        except ValueError:
            raise Refusal("arm log: a line that is not JSON")
        if not isinstance(x, dict) or tuple(sorted(x)) != ARM_KEYS:
            raise Refusal("arm log: keys other than t, session, arm, event, limit")
        if not isinstance(x["t"], str) or not ARM_UTC_RE.match(x["t"]):
            raise Refusal("arm log: t outside its pattern")
        if x["t"].replace("-", "").replace(":", "") != m.group(1):
            raise Refusal("arm log: t differs from the file name")
        if not isinstance(x["session"], str) or not UUID_RE.fullmatch(x["session"]):
            raise Refusal("arm log: session outside its pattern")
        if x["event"] not in ARM_EVENT_ARMS or x["arm"] not in ARM_EVENT_ARMS[x["event"]]:
            raise Refusal("arm log: arm or event outside the shim's enums")
        lim = x["limit"]
        lim_ok = lim is None or (isinstance(lim, int) and not isinstance(lim, bool) and 0 <= lim <= 1000)
        if x["event"] == "default_injected":
            lim_ok = lim == 10 and not isinstance(lim, bool)
        elif x["event"] != "explicit_passthrough":
            lim_ok = lim is None
        if not lim_ok:
            raise Refusal("arm log: limit outside what its event writes")
        out.append({"session": x["session"], "arm": x["arm"], "event": x["event"]})
    return out


def read_live_at(data_dir: str) -> datetime:
    """The go-live instant of the limit arm, from the deploy receipt in the data directory."""
    try:
        value = load_json(os.path.join(data_dir, ARM_DEPLOY)).get("live_at")
    except (OSError, ValueError, AttributeError):
        raise Refusal("arm log: the deploy receipt (limit-arm-deploy.json) cannot be read")
    if not isinstance(value, str) or not ARM_UTC_RE.match(value) or parse_ts(value) is None:
        raise Refusal("arm log: live_at outside its pattern in limit-arm-deploy.json")
    return parse_ts(value)


# ── the session as screens (built in memory, printed, never stored) ──────────────────────

def view(stem: str, paths: list, rules: Rules, expected: str, conns: list, now: datetime, seed: bytes) -> dict:
    sess = Session(stem, paths, rules, expected, conns, now)
    end = sess.start + rules.horizon
    own = [e for e in sess.events if e[0] < end and not e[3].get("isSidechain")]
    items, calls, results = [], {}, {}
    for ts, fi, li, rec in own:
        key = (ts, fi, li)
        msg = rec.get("message")
        if is_prompt(rec):
            items.append({"t": "owner", "key": key, "text": prompt_text(rec)})
            continue
        if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
            continue
        for b in msg["content"]:
            if not isinstance(b, dict):
                continue
            if rec.get("type") == "assistant" and b.get("type") == "text" and isinstance(b.get("text"), str):
                items.append({"t": "text", "key": key, "text": b["text"]})
            elif rec.get("type") == "assistant" and b.get("type") == "tool_use":
                it = {"t": "call", "key": key, "block": b, "nox": rules.nox_tool(b.get("name"))}
                items.append(it)
                if isinstance(b.get("id"), str):
                    calls[b["id"]] = it
            elif rec.get("type") == "user" and b.get("type") == "tool_result":
                tid = b.get("tool_use_id")
                if isinstance(tid, str) and tid not in results:
                    results[tid] = (key, b)
    index = None
    for it in items:
        if it["t"] == "call" and rules.index_kind(it["block"].get("name"), it["block"].get("input")) is not None:
            index = it
            break
    for it in items:
        if it["t"] == "call":
            res = results.get(it["block"].get("id"))
            it["result"] = res
    return {"start": sess.start, "items": items, "index": index, "seed": seed, "stem": stem,
            "cwd": next((e[3]["cwd"] for e in own if isinstance(e[3].get("cwd"), str) and e[3]["cwd"]), None)}


def call_line(b: dict, limit: int) -> str:
    name = clean(b.get("name"), 60)
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    if b.get("name") == "Bash":
        return f"{name}: {one_line(inp.get('command'), limit)}"
    for k in ("file_path", "notebook_path", "path", "pattern", "url", "query", "description", "subagent_type", "skill"):
        if isinstance(inp.get(k), str):
            return f"{name}: {one_line(inp[k], limit)}"
    return f"{name}: {one_line(json.dumps(inp, ensure_ascii=False), limit)}" if inp else name


def call_full(b: dict) -> str:
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    if b.get("name") == "Bash":
        return clean(inp.get("command"), FULL)
    return "\n".join(f"{clean(str(k), 60)}: {clean(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False), 4000)}"
                     for k, v in list(inp.items())[:20])


def before(it: dict, v: dict) -> bool:
    return it["key"] < v["index"]["key"]


def screen1_items(v: dict) -> list:
    return [{"head": "Você", "text": it["text"]} for it in v["items"] if it["t"] == "owner" and before(it, v)]


def screen2_items(v: dict) -> list:
    """Earlier context; nox-mem calls, their results and all agent text after the block collapse into
    ONE block; with no nox-mem call before the decision, the block goes to an HMAC-drawn slot."""
    shown, first_nox = [], None
    for it in v["items"]:
        if not before(it, v):
            continue
        if it["t"] == "call" and it["nox"] is not None:
            if first_nox is None:
                first_nox = len(shown)
            continue
        shown.append(it)
    slot = first_nox if first_nox is not None else decoy_slot(v["seed"], v["stem"], len(shown) + 1)
    out = []
    for i, it in enumerate(shown):
        if i == slot:
            out.append({"head": "", "text": BLOCK, "block": True})
        if it["t"] == "text" and i >= slot:
            continue  # agent text after the block is part of the block
        if it["t"] == "owner":
            out.append({"head": "Você", "text": it["text"]})
        elif it["t"] == "text":
            out.append({"head": "Agente", "text": it["text"]})
        else:
            res = it.get("result")
            if res is not None and res[0] < v["index"]["key"]:
                rb = res[1]
                rtxt = ("[erro] " if rb.get("is_error") else "") + result_text(rb.get("content"))
            else:
                rtxt = "(sem resultado antes da decisão)"
            out.append({"head": "Ação", "text": call_line(it["block"], 300), "full": call_full(it["block"]),
                        "result": rtxt})
    if slot >= len(shown):
        out.append({"head": "", "text": BLOCK, "block": True})
    return out


def screen3_items(v: dict, rec: dict) -> list:
    idx = v["index"]
    out = [{"head": "Decisão", "text": f"{KIND_PT[rec['index_kind']]} — {call_line(idx['block'], 300)}",
            "full": call_full(idx["block"])},
           {"head": "Exposição", "text": f"texto do T2 na hora da decisão: {EXP_PT[rec['exposure_at_index']]}; "
                                         f"nas 24 h: {EXP_PT[rec['exposure_horizon']]}"},
           {"head": "Busca", "text": "antes da decisão: tentou " + ("sim" if rec["timely_attempted"] else "não")
            + ", executou " + ("sim" if rec["timely_executed"] else "não") + ", entregou "
            + ("sim" if rec["timely_delivered"] else "não") + f"; buscas nas 24 h: {rec['searches_attempted']}"}]
    n = 0
    for it in v["items"]:
        if it["t"] != "call" or it["nox"] is None:
            continue
        n += 1
        when = "antes da decisão" if it["key"] < idx["key"] else (
            "na mesma mensagem da decisão" if it["key"] == idx["key"] else "depois da decisão")
        res = it.get("result")
        if res is None:
            rtxt = "(sem resultado)"
        else:
            rtxt = ("[erro] " if res[1].get("is_error") else "") + result_text(res[1].get("content"))
            if not res[0] < idx["key"]:
                rtxt = "(resultado só depois da decisão) " + rtxt
        out.append({"head": f"nox-mem {n} ({when})", "text": call_line(it["block"], 300),
                    "full": call_full(it["block"]), "result": rtxt})
    if n == 0:
        out.append({"head": "nox-mem", "text": "nenhuma chamada nas 24 h"})
    return out


def render_items(items: list) -> list:
    """Numbered preview lines; `v N` shows item N whole."""
    lines = []
    for n, it in enumerate(items, 1):
        if it.get("block"):
            lines.append(f"[{n}] {it['text']}")
            lines.append("")
            continue
        body = clean(it["text"], PREVIEW)
        lines.append(f"[{n}] {it['head']}: " + body.split("\n")[0])
        lines += ["      " + x for x in body.split("\n")[1:12]]
        if "result" in it:
            r = clean(it["result"], PREVIEW).split("\n")
            lines.append("      → " + r[0])
            lines += ["        " + x for x in r[1:10]]
        lines.append("")
    return lines


def item_full(it: dict) -> str:
    if it.get("block"):
        return it["text"]
    out = f"{it['head']}\n" + "─" * 60 + "\n" + clean(it.get("full") or it["text"], FULL)
    if "result" in it:
        out += "\n" + "─" * 60 + "\nResultado:\n" + clean(it["result"], FULL)
    return out + "\n" + "─" * 60 + "\n"


def ask_paged(screen: Screen, header: str, items: list, question: str, answers: dict) -> str:
    lines = render_items(items) or ["(nada)"]
    pages = max(1, -(-len(lines) // PAGE_LINES))
    page, extra = 0, ""
    while True:
        screen.clear()
        body = "\n".join(lines[page * PAGE_LINES:(page + 1) * PAGE_LINES])
        screen.show(f"{header}\n\n{body}\n\nPágina {page + 1} de {pages}   (n = próxima, p = anterior, "
                    f"v N = ver o item N inteiro)\n{extra}\n{question}\n")
        extra = ""
        ans = screen.ask("Resposta e Enter: ")
        if ans in answers:
            return answers[ans]
        if ans == "n":
            page = min(pages - 1, page + 1)
        elif ans == "p":
            page = max(0, page - 1)
        elif ans.startswith("v ") and ans[2:].strip().isdigit() and 1 <= int(ans[2:]) <= len(items):
            extra = "\n" + item_full(items[int(ans[2:]) - 1])


YNU = {"1": "yes", "2": "no", "3": "unsure", "?": "unsure"}
Q_N1 = ("N1. Para tomar BEM essa primeira decisão, o agente precisava de um fato de ANTES desta sessão\n"
        "    que as suas mensagens não deram?   1 sim   2 não   3 não sei")
Q_N3 = ("N3. Sem o nox-mem, o agente poderia ter achado esse fato (repositório, arquivos de memória que\n"
        "    carregam sozinhos, histórico do git)?   1 sim   2 não   3 não sei")
Q_N2B = "N2b. Você acredita que esse fato estava no nox-mem naquele momento?   1 sim   2 não   3 não sei"
Q_X = "X. Antes dessa decisão, você pediu ao agente para consultar a memória?   1 sim   2 não"
Q_Q = ("Q. O que o nox-mem entregou antes da decisão tinha o que era preciso?\n"
       "   1 sim   2 em parte   3 não   4 não se aplica")
Q_N2 = ("N2. Na cópia datada, o fato existia?   1 existia   2 não existia   3 não deu para verificar")


def header(i: int, n: int, tela: int, v: dict) -> str:
    return (f"Censo F0-b — sessão {i} de {n} — tela {tela} de 3\n"
            f"Início: {v['start'].astimezone(BRT).strftime('%d/%m/%Y %H:%M')} (Brasília)    "
            f"Pasta: {home_rel(v['cwd'])}")


# ── N2: dated read-only copy ──────────────────────────────────────────────────────────────

def copy_before(copies_dir: str | None, start: datetime):
    """The latest `daily-main` copy whose snapshot instant (from its name) precedes the start."""
    if not copies_dir or not os.path.isdir(copies_dir):
        return None
    best = None
    for name in os.listdir(copies_dir):
        m = COPY_RE.match(name)
        if not m:
            continue
        at = datetime.strptime(m.group(1), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        path = os.path.join(copies_dir, name)
        if at < start and os.path.isfile(path) and (best is None or at > best[0]):
            best = (at, path)
    return best


def open_ro(path: str) -> sqlite3.Connection:
    """Read-only by URI after checking the file exists (a missing path never becomes a new database)."""
    real = os.path.realpath(path)
    if not os.path.isfile(real):
        raise Refusal("copy missing")
    con = sqlite3.connect(f"file:{quote(real)}?mode=ro&immutable=1", uri=True)
    con.execute("PRAGMA query_only = ON")
    return con


def lookup(con: sqlite3.Connection, terms: list) -> list:
    terms = [t for t in terms if t][:6]
    if not terms:
        return []
    esc = [t.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") for t in terms]
    where = " AND ".join("chunk_text LIKE ? ESCAPE '\\'" for _ in esc)
    rows = con.execute(f"SELECT source_file, chunk_text FROM chunks WHERE {where} LIMIT 8",
                       [f"%{t}%" for t in esc]).fetchall()
    return rows


def ask_n2(screen: Screen, copy: tuple) -> str:
    at, path = copy
    con = open_ro(path)
    try:
        shown = ""
        while True:
            screen.clear()
            screen.show(f"Existência (N2) — cópia do banco de {at.strftime('%d/%m/%Y %H:%M')} UTC, anterior ao "
                        f"início da sessão; aberta só para leitura.\n{shown}\n")
            terms = screen.ask("Termos para procurar na cópia (Enter vazio = terminar a busca): ")
            if not terms:
                break
            hits = lookup(con, terms.split())
            shown = "\n".join(f"• {clean(s, 120)}\n  {one_line(t, 500)}" for s, t in hits) or "(nada encontrado)"
    finally:
        con.close()
    while True:
        ans = screen.ask(Q_N2 + "\nResposta e Enter: ")
        if ans in ("1", "2", "3"):
            return {"1": "existed", "2": "absent", "3": "not_verifiable"}[ans]


# ── exporter (separate process; ids, enums and flags only) ───────────────────────────────

def export(command: str, data_dir: str, lines: list, extra: list | None = None) -> str:
    payload = "".join(json.dumps(x, sort_keys=True) + "\n" for x in lines)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")}
    proc = subprocess.run([sys.executable, "-I", EXPORTER, command, "--data-dir", data_dir] + (extra or []),
                          input=payload, capture_output=True, text=True, env=env, timeout=300)
    if proc.returncode != 0:
        raise Refusal("exporter refused: " + (proc.stderr.strip().splitlines() or ["?"])[-1][:120])
    return proc.stdout.strip()


def flags(rec: dict, arm: str) -> dict:
    tri = lambda x: "na" if x is None else ("true" if x else "false")  # noqa: E731
    return {"index_kind": rec["index_kind"], "timely_attempted": tri(rec["timely_attempted"]),
            "timely_executed": tri(rec["timely_executed"]), "timely_delivered": tri(rec["timely_delivered"]),
            "any_search": "true" if rec["searches_attempted"] > 0 else "false",
            "exposure_at_index": rec["exposure_at_index"], "exposure_horizon": rec["exposure_horizon"], "arm": arm}


# ── the batch ────────────────────────────────────────────────────────────────────────────

def label_one(screen: Screen, i: int, n: int, v: dict, rec: dict) -> dict:
    h1 = (header(i, n, 1, v) + "\nDecisão índice = a primeira ação que edita arquivo, escreve arquivo ou lança agente."
          f"\nNesta sessão ela foi do tipo: {KIND_PT[rec['index_kind']]}")
    n1 = ask_paged(screen, h1 + "\nSuas mensagens até essa decisão (sem ações do agente):", screen1_items(v),
                   Q_N1, YNU)
    items2 = screen2_items(v)
    h2 = header(i, n, 2, v) + "\nO que veio antes da decisão (sem a decisão; o bloco neutro aparece em toda sessão):"
    n3 = ask_paged(screen, h2, items2, f"N1 = {n1} (travado).\n" + Q_N3, YNU)
    n2b = ask_paged(screen, h2, items2, f"N1 = {n1}, N3 = {n3} (travados).\n" + Q_N2B, YNU)
    x = ask_paged(screen, h2, items2, f"N1 = {n1}, N3 = {n3}, N2b = {n2b} (travados).\n" + Q_X,
                  {"1": "yes", "2": "no"})
    return {"n1": n1, "n3": n3, "n2b": n2b, "x": x}


def cmd_batch(args) -> int:
    reason = refuse_reason(os.environ, sys.stdin, sys.stdout)
    if reason:
        raise Refusal(reason)
    seed = read_seed(args.data_dir, registered_seed_sha())
    rules = Rules(load_json(f0_extract.RULES_PATH))
    f0_extract.check_retention(args.settings, rules.raw["min_retention_days"])
    import stage0_checks  # the stage-0 gate (§3: fail-closed)
    if any(row[1] != "pass" for row in stage0_checks.status_table(args.data_dir)):
        raise Refusal("stage 0 has not passed: no real data is read")
    expected = f0_extract.read_expected(args.data_dir)
    # §6 arm, read before anything is written: once the arm is deployed (its receipt is in the data
    # directory) a batch without the shim's log would store every session as not_live, so it refuses
    if args.arm_log:
        arm_events, live_at = read_arm_log(args.arm_log), read_live_at(args.data_dir)
    elif os.path.exists(os.path.join(args.data_dir, ARM_DEPLOY)):
        raise Refusal("the limit arm is live (limit-arm-deploy.json): pass --arm-log DATA_DIR/shim-arm")
    else:
        arm_events, live_at = None, None
    now = datetime.now(timezone.utc)
    sys.stdout.write(CLEAR + "Lendo as sessões da janela (só em memória)…\n")
    sys.stdout.flush()
    conns = f0_extract.load_mcp_connections(args.mcp_glob, rules.raw["mcp_connection_prefixes"])
    chosen, snap = scan(args.projects_root, rules, expected, conns, read_pilot(args.data_dir), seed, now)
    queue = read_queue(args.data_dir)
    new = sorted(sid for sid in chosen if sid not in queue)
    lost = sorted(sid for sid, st in queue.items() if st == "pending" and sid not in chosen)
    batch_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    head = dict({"kind": "batch", "batch_utc": batch_utc, "seed_sha256": hashlib.sha256(seed).hexdigest()}, **snap)
    export("open", args.data_dir, [head] + [{"kind": "queue", "session_id": s} for s in new]
           + [{"kind": "lost", "session_id": s} for s in lost])
    todo = {sid for sid, st in queue.items() if st == "pending" and sid in chosen} | set(new)
    todo = sorted(todo, key=lambda s: order_key(seed, s))  # HMAC order: no session order to learn from
    screen = Screen()
    done = 0
    for i, sid in enumerate(todo, 1):
        paths, rec = chosen[sid]
        base = {"kind": "commit", "batch_utc": batch_utc, "session_id": sid}
        fl = flags(rec, arm_of(arm_events, sid, parse_ts(rec["start_utc"]), live_at))
        if rec["index_kind"] == "none":
            export("commit", args.data_dir, [dict(base, n1="not_applicable_no_index", n3="not_asked", n2b="not_asked",
                                                  x="not_asked", q="not_asked", n2="not_asked", **fl)])
            done += 1
            continue
        v = view(sid, paths, rules, expected, (conns.get(sid) or {}).get("conn", []), now, seed)
        if v["index"] is None or rules.index_kind(v["index"]["block"].get("name"),
                                                  v["index"]["block"].get("input")) != rec["index_kind"]:
            raise Refusal("viewer and frozen extractor disagree on the index decision")
        labels = label_one(screen, i, len(todo), v, rec)
        export("reveal", args.data_dir, [{"kind": "reveal", "session_id": sid}])
        h3 = header(i, len(todo), 3, v) + "\nREVELAÇÃO: a decisão, as buscas, a exposição e o que o nox-mem entregou."
        q = ask_paged(screen, h3, screen3_items(v, rec),
                      "N1, N3, N2b e X travados.\n" + Q_Q, {"1": "yes", "2": "partly", "3": "no", "4": "not_applicable"})
        n2 = "not_verifiable"
        copy = copy_before(args.n2_copies, v["start"]) if labels["n1"] in ("yes", "unsure") else None
        if copy is not None:
            n2 = ask_n2(screen, copy)
        export("commit", args.data_dir, [dict(base, q=q, n2=n2, **labels, **fl)])
        done += 1
        del v
    out = export("backup", args.data_dir, [], ["--copy-to", args.copy_to])
    screen.clear()
    print(f"Concluído. Sessões fechadas neste lote: {done} de {len(todo)}. {out}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["batch"])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--copy-to", required=True)
    ap.add_argument("--n2-copies")
    ap.add_argument("--arm-log")
    ap.add_argument("--projects-root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--mcp-glob", default=os.path.expanduser(
        "~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl"))
    ap.add_argument("--settings", default=os.path.expanduser("~/.claude/settings.json"))
    args = ap.parse_args(argv)

    def bye(*_):
        if sys.stdout.isatty():
            sys.stdout.write(CLEAR)
            sys.stdout.flush()
        raise SystemExit(130)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, bye)
    try:
        return cmd_batch(args)
    except Refusal as exc:
        if sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except EOFError:
        if sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print("aborted: sessions already closed stay counted; one stopped before its reveal comes back next "
              "time, one stopped after it is counted abandoned", file=sys.stderr)
        return 4
    except Exception as exc:  # sanitized: class name only, never a message or a value
        if sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print(f"error: {type(exc).__name__} at batch", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
