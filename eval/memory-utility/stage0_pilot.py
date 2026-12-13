#!/usr/bin/env python3
"""Stage-0 pilot viewer: the owner's two hand checks (FEASIBILITY §4 items 1 and 6). Standard library only.

    stage0_pilot.py init-seed --data-dir DIR      one 32-byte pilot seed, 0600, never overwritten
    stage0_pilot.py strata    --data-dir DIR      item 1: §2.2 strata classifier vs the owner, 20 sessions
    stage0_pilot.py index     --data-dir DIR      item 6: §4 index decision vs the owner, 20 sessions
    stage0_pilot.py strata|index --data-dir DIR --dry-run    pool and draw sizes only, no text, no TTY needed

Census rules (PROTOCOL §5 "Where", §8), applied here:
- runs only in the owner's own interactive terminal: refuses when stdin or stdout is not a terminal or
  when CLAUDECODE, CLAUDE_CODE_SESSION_ID or CI is set;
- strips terminal control sequences from every rendered string; clears the screen AND the scrollback
  before each screen and at exit (also on Ctrl-C);
- never writes rendered text anywhere: the only writes are done by the separate exporter process
  (`stage0_pilot_export.py`), which receives session ids and enum labels only;
- each label is locked when given: there is no way back to an earlier screen.

Pool: sessions started in the comparator period (rules file) whose 24 h horizon has closed, still on disk;
the frozen F4-v2 classifier (`f0_extract.Session.record`) gives the stratum and the index decision. Draw:
sessions ranked by HMAC-SHA256(pilot seed, session id); item 1 takes the 10 lowest-ranked owner sessions
and the 10 lowest-ranked of the rest (worker and every exclusion), shown in a second HMAC order so the
position does not reveal the class; item 6 takes the 20 lowest-ranked owner sessions (item 1's 10 owner
sessions and the next 10), so the pilot removes 20 owner sessions from the comparator, not 30; item 6 is
still a random draw of the owner stratum, the only stratum whose index decision any reading uses (§4, §5).
nox-mem tool calls are never shown (they never count as an index decision, §4).
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import f0_extract  # noqa: E402
from f0_extract import Rules, Session, is_prompt, load_json, mtime_utc, top_level_files  # noqa: E402

EXPORTER = os.path.join(HERE, "stage0_pilot_export.py")
SEED_FILE = "pilot-seed.bin"
REFUSE_ENV = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CI")
N_OWNER_STRATA, N_REST_STRATA, N_INDEX = 10, 10, 20
PAGE = 18
DUMMY_DIGEST = "0" * 64  # exposure is not used here; the frozen digest is never read by this tool
BRT = timezone(timedelta(hours=-3))

CLEAR = "\x1b[3J\x1b[H\x1b[2J\x1b[3J"
_CTRL = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]"          # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?"  # OSC
    r"|\x1b[PX^_][^\x1b]*(?:\x1b\\)?"    # DCS, SOS, PM, APC
    r"|\x1b[ -/]*[0-~]?"                 # other escapes
    r"|[\x00-\x08\x0b-\x1f\x7f-\x9f]"    # C0 (except \t \n) and C1
    r"|[​-‏‪-‮⁦-⁩﻿]"  # zero-width and bidi controls
)


class Refusal(Exception):
    """A precondition failed; the message is a fixed phrase, never source data."""


# ── safety ───────────────────────────────────────────────────────────────────────────────

def refuse_reason(env, stdin, stdout) -> str | None:
    for name in REFUSE_ENV:
        if env.get(name):
            return f"{name} is set: run it in a plain terminal, outside Claude Code and CI"
    if not (stdin.isatty() and stdout.isatty()):
        return "stdin and stdout must be an interactive terminal"
    return None


def clean(text, limit: int | None = None) -> str:
    """Rendered text: control sequences stripped, tabs to spaces, cut at `limit` characters."""
    if not isinstance(text, str):
        return ""
    text = _CTRL.sub("", text.replace("\t", "    ").replace("\r\n", "\n").replace("\r", "\n"))
    if limit is not None and len(text) > limit:
        text = text[:limit] + " …[cortado]"
    return text


def one_line(text, limit: int) -> str:
    return clean(" ⏎ ".join(t.strip() for t in clean(text).split("\n") if t.strip()), limit)


# ── pool and draw ────────────────────────────────────────────────────────────────────────

def read_seed(data_dir: str) -> bytes:
    path = os.path.join(data_dir, SEED_FILE)
    if not os.path.exists(path):
        raise Refusal("pilot seed missing: run init-seed first")
    if os.stat(path).st_mode & 0o077:
        raise Refusal("pilot seed must be 0600")
    with open(path, "rb") as fh:
        seed = fh.read()
    if len(seed) != 32:
        raise Refusal("pilot seed malformed")
    return seed


def rank(seed: bytes, tag: str, sid: str) -> bytes:
    return hmac.new(seed, f"{tag}|{sid}".encode("ascii"), hashlib.sha256).digest()


def load_pool(projects_root: str, rules: Rules, now: datetime) -> list:
    """(session id, paths, stratum, exclusion, index_kind) of every comparator session with a closed horizon."""
    lo, hi = rules.periods["comparator"]
    pool = []
    for stem, paths in sorted(top_level_files(projects_root).items()):
        if not any((mtime_utc(p) or lo - timedelta(days=1)) >= lo for p in paths):
            continue
        sess = Session(stem, paths, rules, DUMMY_DIGEST, [], now)
        if sess.start is None or not (lo <= sess.start < hi) or now < sess.start + rules.horizon:
            continue
        rec = sess.record("comparator")
        pool.append((stem, paths, rec["stratum"], rec["exclusion"], rec["index_kind"]))
    return pool


def draw(pool: list, seed: bytes, check: str) -> list:
    owners = sorted((p for p in pool if p[2] == "owner"), key=lambda p: rank(seed, "draw", p[0]))
    rest = sorted((p for p in pool if p[2] != "owner"), key=lambda p: rank(seed, "draw", p[0]))
    if check == "strata":
        if len(owners) < N_OWNER_STRATA or len(rest) < N_REST_STRATA:
            raise Refusal("pool too small for the strata check")
        chosen = owners[:N_OWNER_STRATA] + rest[:N_REST_STRATA]
    else:
        if len(owners) < N_INDEX:
            raise Refusal("pool too small for the index check")
        chosen = owners[:N_INDEX]
    return sorted(chosen, key=lambda p: rank(seed, f"order-{check}", p[0]))


# ── what a screen shows (built in memory, printed, never stored) ─────────────────────────

def prompt_text(rec: dict) -> str:
    content = rec.get("message", {}).get("content")
    if isinstance(content, str):
        return content
    parts = []
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str):
            parts.append(b["text"])
        elif isinstance(b, dict) and b.get("type") == "image":
            parts.append("[imagem]")
    return "\n".join(parts)


def session_view(stem: str, paths: list, rules: Rules, now: datetime) -> dict:
    """Own records within the horizon, as the frozen extractor orders them (PROTOCOL §2.1, §4)."""
    sess = Session(stem, paths, rules, DUMMY_DIGEST, [], now)
    horizon_end = sess.start + rules.horizon
    own = [e for e in sess.events if e[0] < horizon_end and not e[3].get("isSidechain")]
    prompts = [e for e in own if is_prompt(e[3])]
    cwd = next((e[3]["cwd"] for e in own if isinstance(e[3].get("cwd"), str) and e[3]["cwd"]), None)
    uses = []  # (key, block), the extractor's `uses` order
    for ts, fi, li, rec in own:
        msg = rec.get("message")
        if rec.get("type") == "assistant" and isinstance(msg, dict) and isinstance(msg.get("content"), list):
            for b in msg["content"]:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    uses.append(((ts, fi, li), b))
    index_key, index_kind = None, "none"
    for key, b in uses:
        kind = rules.index_kind(b.get("name"), b.get("input"))
        if kind is not None:
            index_key, index_kind = key, kind
            break
    shown = [(key, b) for key, b in uses if rules.nox_tool(b.get("name")) is None]
    return {"start": sess.start, "cwd": cwd, "prompts": [e[3] for e in prompts[:2]],
            "shown": shown, "index_key": index_key, "index_kind": index_kind}


def short_target(b: dict, limit: int) -> str:
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    name = b.get("name") if isinstance(b.get("name"), str) else "?"
    if name == "Bash":
        return one_line(inp.get("command"), limit)
    for key in ("file_path", "notebook_path", "path", "pattern", "url", "description", "subagent_type",
                "skill", "query"):
        if isinstance(inp.get(key), str):
            return one_line(inp[key], limit)
    if name.startswith("mcp__"):
        return ""
    return ""


def home_rel(path) -> str:
    if not isinstance(path, str):
        return "(sem pasta)"
    home = os.path.expanduser("~")
    return clean("~" + path[len(home):] if path.startswith(home) else path, 160)


def brt(dt: datetime) -> str:
    return dt.astimezone(BRT).strftime("%d/%m/%Y %H:%M")


# ── terminal I/O ─────────────────────────────────────────────────────────────────────────

class Screen:
    def __init__(self, out=None, inp=None):
        self.out = out or sys.stdout
        self.inp = inp or sys.stdin

    def clear(self):
        self.out.write(CLEAR)
        self.out.flush()

    def show(self, text: str):
        self.out.write(text)
        self.out.flush()

    def ask(self, prompt: str) -> str:
        self.show(prompt)
        line = self.inp.readline()
        if line == "":
            raise EOFError
        return line.strip()


def strata_screen(i: int, n: int, v: dict) -> str:
    rows = [f"Check de ESTRATO (item 1) — sessão {i} de {n}\n",
            f"Início: {brt(v['start'])} (Brasília)    Pasta: {home_rel(v['cwd'])}\n\n"]
    if not v["prompts"]:
        rows.append("(nenhuma mensagem de usuário nas primeiras 24 h desta sessão)\n")
    for j, rec in enumerate(v["prompts"]):
        limit = 1200 if j == 0 else 400
        rows.append(("Primeira" if j == 0 else "Segunda") + f" mensagem de usuário (até {limit} caracteres):\n")
        rows.append("─" * 60 + "\n" + clean(prompt_text(rec), limit) + "\n" + "─" * 60 + "\n")
    rows.append("\nQuem abriu esta sessão?\n"
                "  1  você: sessão sua, você mesmo digitou o primeiro pedido\n"
                "  2  worker: agente lançado por outra sessão (membro de time, Agent com nome)\n"
                "  3  fora: automática (agendada, claude -p / SDK, eval ou /tmp) ou sem pedido\n"
                "  ?  não sei\n")
    return "".join(rows)


def index_screen(i: int, n: int, v: dict, page: int) -> str:
    shown = v["shown"]
    pages = max(1, -(-len(shown) // PAGE))
    rows = [f"Check de DECISÃO ÍNDICE (item 6) — sessão {i} de {n}\n",
            f"Início: {brt(v['start'])} (Brasília)    Pasta: {home_rel(v['cwd'])}\n"]
    if v["prompts"]:
        rows.append("Pedido inicial: " + one_line(prompt_text(v["prompts"][0]), 300) + "\n")
    rows.append(f"\nAções da própria sessão nas primeiras 24 h ({len(shown)}; as de memória nox-mem foram omitidas):\n")
    for k in range(page * PAGE, min(len(shown), (page + 1) * PAGE)):
        key, b = shown[k]
        name = clean(b.get("name"), 40)
        rows.append(f"  {k + 1:>4}  {key[0].astimezone(BRT).strftime('%H:%M:%S')}  {name:<18} "
                    f"{short_target(b, 110)}\n")
    if not shown:
        rows.append("  (nenhuma ação)\n")
    rows.append(f"Página {page + 1} de {pages}   (n = próxima, p = anterior, v N = ver a ação N inteira)\n\n"
                "Qual é a PRIMEIRA ação que muda alguma coisa? Muda: editar ou escrever arquivo; lançar agente;\n"
                "comando que altera arquivo, git, processo, banco, publicação ou máquina remota; ferramenta\n"
                "MCP que cria, envia ou altera algo. Ler, listar, buscar e só imprimir não mudam.\n"
                "  número = essa ação    0 = nenhuma nas 24 h    ? = não sei\n")
    return "".join(rows)


def detail_screen(v: dict, k: int) -> str:
    key, b = v["shown"][k]
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    if b.get("name") == "Bash":
        body = clean(inp.get("command"), 2000)
    else:
        body = "\n".join(f"{clean(str(x), 40)}: {clean(y if isinstance(y, str) else json.dumps(y), 400)}"
                         for x, y in list(inp.items())[:12])
    return (f"Ação {k + 1} — {clean(b.get('name'), 60)} — {key[0].astimezone(BRT).strftime('%d/%m %H:%M:%S')}\n"
            + "─" * 60 + "\n" + body + "\n" + "─" * 60 + "\n")


def strata_class(stratum: str) -> str:
    return stratum if stratum in ("owner", "worker") else "excluded"


def index_relation(answer: int | None, v: dict) -> str:
    """Agreement on the decision's position in the total order (timestamp, file, line), PROTOCOL §4."""
    if answer is None:
        return "unsure"
    ckey = v["index_key"]
    if answer == 0:
        return "both_none" if ckey is None else "owner_none_classifier_some"
    okey = v["shown"][answer - 1][0]
    if ckey is None:
        return "owner_some_classifier_none"
    if okey == ckey:
        return "same"
    return "owner_earlier" if okey < ckey else "owner_later"


def label_strata(screen: Screen, chosen: list, rules: Rules, now: datetime) -> list:
    labels = []
    mapping = {"1": "owner", "2": "worker", "3": "excluded", "?": "unsure"}
    for i, (stem, paths, stratum, _excl, _kind) in enumerate(chosen, 1):
        v = session_view(stem, paths, rules, now)
        while True:
            screen.clear()
            screen.show(strata_screen(i, len(chosen), v))
            ans = screen.ask("Resposta (1/2/3/?) e Enter: ")
            if ans in mapping:
                break
        labels.append({"kind": "label", "classifier": strata_class(stratum), "label": mapping[ans]})
        del v
    return labels


def label_index(screen: Screen, chosen: list, rules: Rules, now: datetime) -> list:
    labels = []
    for i, (stem, paths, _stratum, _excl, rec_kind) in enumerate(chosen, 1):
        v = session_view(stem, paths, rules, now)
        if v["index_kind"] != rec_kind:
            raise Refusal("viewer and frozen extractor disagree on the index decision")
        page, pages, extra = 0, max(1, -(-len(v["shown"]) // PAGE)), ""
        while True:
            screen.clear()
            screen.show(index_screen(i, len(chosen), v, page) + extra)
            extra = ""
            ans = screen.ask("Resposta e Enter: ")
            if ans == "n":
                page = min(pages - 1, page + 1)
            elif ans == "p":
                page = max(0, page - 1)
            elif ans.startswith("v ") and ans[2:].strip().isdigit() and 1 <= int(ans[2:]) <= len(v["shown"]):
                extra = "\n" + detail_screen(v, int(ans[2:]) - 1)
            elif ans == "?":
                answer = None
                break
            elif ans.isdigit() and 0 <= int(ans) <= len(v["shown"]):
                answer = int(ans)
                break
        labels.append({"kind": "label", "classifier_kind": v["index_kind"],
                       "relation": index_relation(answer, v)})
        del v
    return labels


# ── exporter (separate process; ids and enums only) ──────────────────────────────────────

def export(command: str, data_dir: str, lines: list) -> str:
    payload = "".join(json.dumps(x, sort_keys=True) + "\n" for x in lines)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")}
    proc = subprocess.run([sys.executable, "-I", EXPORTER, command, "--data-dir", data_dir],
                          input=payload, capture_output=True, text=True, env=env, timeout=120)
    if proc.returncode != 0:
        raise Refusal("exporter refused: " + (proc.stderr.strip().splitlines() or ["?"])[-1][:120])
    return proc.stdout.strip()


# ── commands ─────────────────────────────────────────────────────────────────────────────

def cmd_init_seed(args) -> int:
    f0_extract.ensure_private_dir(args.data_dir)
    path = os.path.join(args.data_dir, SEED_FILE)
    if os.path.exists(path):
        raise Refusal("pilot seed already exists")
    seed = os.urandom(32)
    f0_extract.write_private(path, seed)
    print(f"pilot seed written; sha256: {hashlib.sha256(seed).hexdigest()}")
    return 0


def cmd_check(args, check: str) -> int:
    rules = Rules(load_json(f0_extract.RULES_PATH))
    now = datetime.now(timezone.utc)
    if not args.dry_run:
        reason = refuse_reason(os.environ, sys.stdin, sys.stdout)
        if reason:
            raise Refusal(reason)
    seed = read_seed(args.data_dir)
    t0 = time.time()
    if not args.dry_run:
        sys.stdout.write(CLEAR + "Lendo as sessões do período de comparação (só em memória)…\n")
        sys.stdout.flush()
    pool = load_pool(args.projects_root, rules, now)
    chosen = draw(pool, seed, check)
    n_owner = sum(1 for p in pool if p[2] == "owner")
    if args.dry_run:
        print(f"pool: {len(pool)} (owner {n_owner}, rest {len(pool) - n_owner}); drawn: {len(chosen)}; "
              f"seconds: {int(time.time() - t0)}")
        return 0
    print(export("pilot-ids", args.data_dir, [{"session_id": p[0]} for p in chosen]))
    screen = Screen()
    labels = (label_strata if check == "strata" else label_index)(screen, chosen, rules, now)
    screen.clear()
    header = {"kind": "header", "check": check, "run_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "pool_total": len(pool), "pool_owner": n_owner, "pool_rest": len(pool) - n_owner,
              "drawn": len(chosen)}
    result = export("counts", args.data_dir, [header] + labels + [{"kind": "end", "labelled": len(labels)}])
    screen.clear()
    print("Concluído. " + result)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["init-seed", "strata", "index"])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--projects-root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--dry-run", action="store_true", help="pool and draw sizes only; no text shown")
    args = ap.parse_args(argv)
    interactive = args.command != "init-seed" and not args.dry_run

    def bye(*_):
        if interactive and sys.stdout.isatty():
            sys.stdout.write(CLEAR)
            sys.stdout.flush()
        raise SystemExit(130)

    if interactive:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, bye)
    try:
        if args.command == "init-seed":
            return cmd_init_seed(args)
        return cmd_check(args, args.command)
    except Refusal as exc:
        if interactive and sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except EOFError:
        if sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print("aborted: no counts written (the drawn ids stay in pilot-ids.txt)", file=sys.stderr)
        return 4
    except Exception as exc:  # sanitized: class name only, never a message or a value
        if interactive and sys.stdout.isatty():
            sys.stdout.write(CLEAR)
        print(f"error: {type(exc).__name__} at {args.command}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
