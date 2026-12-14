#!/usr/bin/env python3
"""Stage-0 pilot viewer: the owner's two hand checks (FEASIBILITY §4 items 1 and 6). Standard library only.

    stage0_pilot.py init-seed --data-dir DIR      one 32-byte pilot seed, 0600, never overwritten
    stage0_pilot.py strata    --data-dir DIR      item 1: §2.2 strata classifier vs the owner, 20 sessions
    stage0_pilot.py index     --data-dir DIR      item 6: §4 index decision vs the owner, 20 sessions
    stage0_pilot.py index-recheck --round N --data-dir DIR
                                                  item 6 again, after a conformity correction: 20 NEW
                                                  owner sessions (none in pilot-ids.txt), drawn with a
                                                  new HMAC tag
    stage0_pilot.py strata|index|index-recheck --data-dir DIR --dry-run
                                                  pool and draw sizes only, no text, no TTY needed

Census rules (PROTOCOL §5 "Where", §8), applied here:
- runs only in the owner's own interactive terminal: refuses when stdin or stdout is not a terminal or
  when CLAUDECODE, CLAUDE_CODE_SESSION_ID or CI is set;
- strips terminal control sequences from every rendered string; clears the screen AND the scrollback
  before each screen and at exit (also on Ctrl-C);
- never writes rendered text anywhere: the only writes are done by the separate exporter process
  (`stage0_pilot_export.py`), which receives session ids and enum labels only;
- each label is locked when given: there is no way back to an earlier screen.

Pool: sessions started in the comparator period (rules file) whose 24 h horizon has closed, still on disk;
the registered F4 classifier (`f0_extract.Session.record`, today F4-v4; the index checks refuse unless the
package files match the latest release registered in PROTOCOL.md §9.2) gives the stratum and the index
decision. Since Amendment 2 (PROTOCOL §4, §12) the index decision checked is the PRIMARY one: the first own
Edit, Write, MultiEdit, NotebookEdit, Agent or Task within the horizon, and the screen asks the owner for
exactly that, so item 6 checks the extraction of a mechanical event (ordering, horizon, sidechain, dedup).
Draw:
sessions ranked by HMAC-SHA256(pilot seed, session id); item 1 takes the 10 lowest-ranked owner sessions
and the 10 lowest-ranked of the rest (worker and every exclusion), shown in a second HMAC order so the
position does not reveal the class; item 6 takes the 20 lowest-ranked owner sessions (item 1's 10 owner
sessions and the next 10), so the pilot removes 20 owner sessions from the comparator, not 30; item 6 is
still a random draw of the owner stratum, the only stratum whose index decision any reading uses (§4, §5).
nox-mem tool calls are never shown (they never count as an index decision, §4).

Re-check (PROTOCOL §12, F4-v3, Amendment 2): the 20 sessions of the failed item-6 check were used to
diagnose the predicate, so they are calibration sessions; `index-recheck --round N` draws 20 owner sessions
that are neither in `pilot-ids.txt` nor in an earlier round's list (`stage0/recheck-MM-ids.txt`, M < N),
ranked by HMAC-SHA256(pilot seed, "recheck-N|id"). Sessions that feed no reading
come first: those started before the comparator (still on disk, last changed within 28 days, so none is
pruned mid-check); the comparator fills the rest, and the counts say how many comparator owner sessions
remain for the reading. The round's ids are kept (`stage0/recheck-NN-ids.txt`), so a run aborted mid-way
shows the same 20 sessions again instead of drawing new ones. `index` refuses once an item-6 counts file
exists.

Each item-6 label carries closed categories of the owner's pick and of the classifier's pick (built-in
tool name, Bash verb from a closed list, MCP tool short name; never arguments, paths or text), the kind
the registered release gives the owner's pick and the rule that fired, so a failed check can be diagnosed
from counts.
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
import stage0_pilot_export as vocab  # noqa: E402  (closed category lists only; the exporter runs apart)
from f0_extract import Rules, Session, is_prompt, load_json, mtime_utc, top_level_files  # noqa: E402

EXPORTER = os.path.join(HERE, "stage0_pilot_export.py")
PROTOCOL_PATH = os.path.join(HERE, "PROTOCOL.md")
SEED_FILE = "pilot-seed.bin"
PILOT_IDS = "pilot-ids.txt"
RECHECK_MTIME_MARGIN = timedelta(days=28)  # transcripts are pruned 30 days after their last change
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


def load_recheck_pool(projects_root: str, rules: Rules, now: datetime) -> list:
    """(id, paths, stratum, exclusion, index_kind, origin, drawable) of every session on disk with a closed
    horizon started before the transition: origin `no_reading` before the comparator, `comparator` inside
    it; `drawable` when every file changed within 28 days, so none is pruned before it is labelled."""
    comp_lo, comp_hi = rules.periods["comparator"]
    recent = now - RECHECK_MTIME_MARGIN
    pool = []
    for stem, paths in sorted(top_level_files(projects_root).items()):
        mts = [mtime_utc(p) for p in paths]
        if any(m is None for m in mts):
            continue
        sess = Session(stem, paths, rules, DUMMY_DIGEST, [], now)
        if sess.start is None or sess.start >= comp_hi or now < sess.start + rules.horizon:
            continue
        rec = sess.record("comparator")
        origin = "comparator" if sess.start >= comp_lo else "no_reading"
        pool.append((stem, paths, rec["stratum"], rec["exclusion"], rec["index_kind"], origin, min(mts) >= recent))
    return pool


def read_pilot_ids(data_dir: str) -> set:
    path = os.path.join(data_dir, PILOT_IDS)
    if not os.path.exists(path):
        raise Refusal("no pilot-ids.txt: the re-check follows a labelled item-6 check")
    with open(path, encoding="ascii", errors="replace") as fh:
        ids = {line.strip() for line in fh if line.strip()}
    if not all(f0_extract.UUID_RE.match(i) for i in ids):
        raise Refusal("pilot-ids.txt: not a uuid line")
    return ids


def read_earlier_round_ids(data_dir: str, round_no: int) -> set:
    """Every id of rounds 1 .. round_no - 1. Fail-closed (Kimi A2): a missing earlier list refuses, so a
    damaged data directory can never let an earlier round's session be drawn again."""
    out: set = set()
    for r in range(1, round_no):
        ids = read_round_ids(data_dir, r)
        if ids is None:
            raise Refusal(f"the ids of re-check round {r} are missing: round {round_no} cannot exclude them")
        out |= ids
    return out


def read_round_ids(data_dir: str, round_no: int) -> set | None:
    """The ids an earlier, aborted run of this round drew (`stage0/recheck-NN-ids.txt`), if any."""
    path = os.path.join(data_dir, "stage0", f"recheck-{round_no:02d}-ids.txt")
    if not os.path.exists(path):
        return None
    with open(path, encoding="ascii", errors="replace") as fh:
        ids = {line.strip() for line in fh if line.strip()}
    if len(ids) != N_INDEX or not all(f0_extract.UUID_RE.match(i) for i in ids):
        raise Refusal("round ids file malformed")
    return ids


def draw_recheck(pool: list, seed: bytes, round_no: int, pilot: set, round_ids: set | None = None,
                 earlier: set | None = None) -> tuple:
    """20 drawable owner sessions outside `pilot` and outside `earlier` (every id of an earlier round's
    list; they are in `pilot` too, and excluded again here so a damaged pilot list cannot bring one back):
    those feeding no reading first, then the comparator. `round_ids`, when an earlier run of this round
    was aborted, are shown again as they are (they are in `pilot` already); none is replaced. Also the
    sizes the counts file records, so the loss to the comparator reading is explicit."""
    tag = f"recheck-{round_no}"
    owners = [p for p in pool if p[2] == "owner"]
    earlier = set(earlier or ())
    if round_ids and round_ids & earlier:
        raise Refusal("round ids overlap an earlier round")
    pilot = pilot | earlier
    exclude = pilot - (round_ids or set())
    cand = [p for p in owners if p[6] and p[0] not in exclude]
    first = sorted((p for p in cand if p[5] == "no_reading"), key=lambda p: rank(seed, tag, p[0]))
    if round_ids:
        by_id = {p[0]: p for p in owners}
        if not round_ids <= set(by_id):
            raise Refusal("a session of this re-check round is gone: use the next round")
        chosen = [by_id[i] for i in round_ids]
    else:
        then = sorted((p for p in cand if p[5] == "comparator"), key=lambda p: rank(seed, tag, p[0]))
        chosen = (first + then)[:N_INDEX]
        if len(chosen) < N_INDEX:
            raise Refusal("pool too small for the index re-check")
    taken = pilot | {p[0] for p in chosen}
    comp_owner = [p for p in owners if p[5] == "comparator"]
    from_comp = sum(1 for p in chosen if p[5] == "comparator")
    sizes = {"pool_no_reading_owner": len(first), "pool_comparator_owner": len(comp_owner),
             "drawn_from_no_reading": N_INDEX - from_comp, "drawn_from_comparator": from_comp,
             "comparator_owner_remaining": sum(1 for p in comp_owner if p[0] not in taken)}
    return sorted(chosen, key=lambda p: rank(seed, f"order-{tag}", p[0])), sizes


def registered_release(protocol_path: str = PROTOCOL_PATH) -> tuple:
    """(release, {file: sha256}) of the latest F4 release whose §9.2 table names package-path files."""
    with open(protocol_path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    best = None
    for i, line in enumerate(lines):
        m = re.match(r"^\*\*(F4-v([0-9]+))\*\*", line)
        if not m:
            continue
        rows, started = {}, False
        for row in lines[i + 1:]:
            if row.startswith("|"):
                started = True
                r = re.match(r"^\|\s*`([^`/]+)`\s*\|\s*`([0-9a-f]{64})`\s*\|\s*$", row)
                if r:
                    rows[r.group(1)] = r.group(2)
            elif started:
                break
        if rows and (best is None or int(m.group(2)) > best[0]):
            best = (int(m.group(2)), m.group(1), rows)
    if best is None:
        raise Refusal("no F4 release registered in PROTOCOL.md")
    return best[1], best[2]


def package_hashes() -> dict:
    return {"f0_extract.py": f0_extract.sha256_file(os.path.abspath(f0_extract.__file__)),
            "f0_record.schema.json": f0_extract.sha256_file(f0_extract.SCHEMA_PATH),
            "f0_rules.json": f0_extract.sha256_file(f0_extract.RULES_PATH)}


def check_registered() -> tuple:
    release, rows = registered_release()
    have = package_hashes()
    if rows != have:
        raise Refusal(f"package files differ from the registered {release}: register them first (§3, §9.2)")
    return release, have


def bash_category(cmd) -> str:
    """Closed verb category of a Bash command: the first segment that is not only shell state."""
    if not isinstance(cmd, str) or not cmd.strip():
        return "bash:empty"
    for seg in re.split(r"&&|\|\||;|\||\n", cmd):
        toks = seg.strip().split()
        while toks and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0])
                        or toks[0] in ("sudo", "env", "time", "nohup", "exec", "command", "(", "{")):
            toks = toks[1:]
        if not toks or toks[0] in ("cd", "export", "set", "source", ".", "true", ":", "unset", "umask"):
            continue
        return "bash:" + _verb_category(toks)
    return "bash:shell_only"


_SCRIPT_EXT = (".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs", ".ts", ".mts", ".cts", ".rb", ".pl")


def _verb_category(toks: list) -> str:
    v = toks[0].strip("()")
    base = v.rsplit("/", 1)[-1]
    if base == "ship.sh":
        return "ship"
    if ("/" in v or v.startswith(".")) and base.endswith(_SCRIPT_EXT):
        return "path_script"
    if re.match(r"^python3(?:\.[0-9]+)?$", base):
        base = "python3"
    if base == "git":
        rest = toks[1:]
        while rest and rest[0] in ("-C", "-c", "--git-dir", "--work-tree"):
            rest = rest[2:]
        while rest and rest[0].startswith("--"):
            rest = rest[1:]
        sub = rest[0] if rest else ""
        return "git_" + (sub.replace("-", "_") if sub in vocab.GIT_SUBS else "other")
    if base == "gh":
        sub = toks[1] if len(toks) > 1 else ""
        return "gh_" + (sub if sub in vocab.GH_SUBS else "other")
    if base in vocab.PKG_MGRS:
        sub = toks[1] if len(toks) > 1 else ""
        sub = {"i": "install", "run-script": "run", "t": "test"}.get(sub, sub)
        return f"{base}_" + (sub if sub in vocab.PKG_SUBS else "other")
    if base in vocab.INTERPRETERS:
        mode = "other"
        for t in toks[1:]:
            if t in ("-c", "-e", "--eval", "-") or t.startswith("<<"):
                mode = "inline"
                break
            if t == "-m":
                mode = "module"
                break
            if t.startswith("-"):
                continue
            mode = "script" if t.endswith(_SCRIPT_EXT) else "other"
            break
        return f"{base}_{mode}"
    if base in vocab.BASH_VERBS:
        return base
    return "other"


def pick_category(b) -> str:
    """Closed category of one tool use: never an argument, a path or text. Since F4-v4 no MCP tool can be
    an index decision, so every MCP tool is `mcp:other` (Codex 4): no server's own tool name is stored."""
    if not isinstance(b, dict):
        return "none"
    name = b.get("name") if isinstance(b.get("name"), str) else ""
    if name == "Bash":
        inp = b.get("input") if isinstance(b.get("input"), dict) else {}
        return bash_category(inp.get("command"))
    if name.startswith("mcp__"):
        return "mcp:other"
    return "tool:" + (name if name in vocab.BUILTINS else "other")


def pick_rule(rules: Rules, b) -> str:
    """Which part of the §4 predicate the registered rules use for this tool use. Since Amendment 2 the
    primary predicate has only tools (`tool`), so the Bash and MCP branches below no longer fire."""
    if not isinstance(b, dict):
        return "none"
    kind = rules.index_kind(b.get("name"), b.get("input"))
    if kind is None:
        return "none"
    if kind in ("edit", "agent"):
        return "tool"
    if kind == "mcp_write":
        return "mcp_token"
    cmd = b["input"]["command"]
    n = next(i for i, p in enumerate(rules.bash_patterns) if p.search(cmd))
    return f"bash_rule_{n:02d}"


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
    # (key, block) in the extractor's `uses` order. The key adds the block's position within its message
    # (Codex 2): two calls of one message share (timestamp, file, line), and the owner's pick must be
    # compared with the classifier's CALL, not with its record. Timeliness keeps the extractor's
    # per-message order (§4); only the item-6 comparison uses the block position.
    uses = []
    for ts, fi, li, rec in own:
        msg = rec.get("message")
        if rec.get("type") == "assistant" and isinstance(msg, dict) and isinstance(msg.get("content"), list):
            for bi, b in enumerate(msg["content"]):
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    uses.append(((ts, fi, li, bi), b))
    index_key, index_kind, index_block = None, "none", None
    for key, b in uses:
        kind = rules.index_kind(b.get("name"), b.get("input"))
        if kind is not None:
            index_key, index_kind, index_block = key, kind, b
            break
    shown = [(key, b) for key, b in uses if rules.nox_tool(b.get("name")) is None]
    return {"start": sess.start, "cwd": cwd, "prompts": [e[3] for e in prompts[:2]],
            "shown": shown, "index_key": index_key, "index_kind": index_kind, "index_block": index_block}


# The TYPE of each built-in tool, shown beside its name on the item-6 screen (the owner read "Read x" and
# "Edit x" as the same action when the file column dominated). Neutral nouns or verbs of what the tool is;
# Bash and MCP get a type with NO hint of mutating or not: judging those is the owner's task.
TOOL_TYPES = {
    "Read": "lê arquivo", "NotebookRead": "lê arquivo", "Edit": "edita arquivo", "MultiEdit": "edita arquivo",
    "NotebookEdit": "edita arquivo", "Write": "escreve arquivo", "Grep": "busca texto", "Glob": "lista arquivos",
    "LS": "lista arquivos", "Bash": "comando", "Agent": "lança agente", "Task": "lança agente",
    "Skill": "carrega skill", "ToolSearch": "carrega ferramenta", "WebSearch": "busca/abre web",
    "WebFetch": "busca/abre web", "TodoWrite": "lista de tarefas", "TaskCreate": "tarefas do time",
    "TaskUpdate": "tarefas do time", "TaskGet": "tarefas do time", "TaskList": "tarefas do time",
    "TaskOutput": "tarefas do time", "SendMessage": "mensagem a agente", "AskUserQuestion": "pergunta a você",
    "EnterPlanMode": "modo plano", "ExitPlanMode": "modo plano", "EnterWorktree": "worktree",
    "ExitWorktree": "worktree", "Monitor": "monitor", "Workflow": "fluxo de agentes",
    "KillShell": "processo de fundo", "TaskStop": "processo de fundo", "BashOutput": "saída de comando",
    "CronCreate": "agendamento", "CronDelete": "agendamento", "CronList": "agendamento",
    "SlashCommand": "comando /", "LSP": "análise de código",
}
MCP_TYPE = "ferramenta MCP"
OTHER_TYPE = "outra ferramenta"
TYPE_HINT = "Olhe o TIPO da ação, não o arquivo: o mesmo arquivo pode aparecer lido antes e editado depois.\n"
# Amendment 2 (PROTOCOL §4, §12): the owner is asked for the PRIMARY index decision in his own words; the
# three types are the TOOL_TYPES of exactly the edit and agent tools of the rules (a test pins this).
INDEX_TYPES = ("edita arquivo", "escreve arquivo", "lança agente")
INDEX_QUESTION = ('Qual é a PRIMEIRA ação do tipo "edita arquivo", "escreve arquivo" ou "lança agente"?\n'
                  "  número = essa ação    0 = nenhuma nas 24 h    ? = não sei\n")


def tool_type(name) -> str:
    if not isinstance(name, str):
        return OTHER_TYPE
    if name.startswith("mcp__"):
        return MCP_TYPE
    return TOOL_TYPES.get(name, OTHER_TYPE)


def display_name(name) -> str:
    """Tool name as shown: an MCP tool as `<server's last segment>/<tool>`, so a long server prefix never
    cuts the tool's own name (`plugin_context-mode_context-mode` + `ctx_execute` → `context-mode/ctx_execute`)."""
    if not isinstance(name, str):
        return "?"
    parts = name.split("__")
    if name.startswith("mcp__") and len(parts) >= 3:
        name = parts[1].split("_")[-1] + "/" + "__".join(parts[2:])
    return clean(name, 40)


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


def index_screen(i: int, n: int, v: dict, page: int, title: str = "Check de DECISÃO ÍNDICE (item 6)") -> str:
    shown = v["shown"]
    pages = max(1, -(-len(shown) // PAGE))
    lo, hi = page * PAGE, min(len(shown), (page + 1) * PAGE)
    rows = [f"{title} — sessão {i} de {n}\n",
            f"Início: {brt(v['start'])} (Brasília)    Pasta: {home_rel(v['cwd'])}\n"]
    if pages > 1:
        rows.append(f"\n>>> ATENÇÃO: {len(shown)} ações em {pages} PÁGINAS. Você está na PÁGINA {page + 1} DE {pages} "
                    f"(ações {lo + 1}–{hi}). Digite n e Enter para a próxima página. <<<\n")
    if v["prompts"]:
        rows.append("Pedido inicial: " + one_line(prompt_text(v["prompts"][0]), 300) + "\n")
    rows.append(f"\nAções da própria sessão nas primeiras 24 h ({len(shown)}; as de memória nox-mem foram omitidas):\n")
    rows.append(TYPE_HINT)
    if shown:
        rows.append(f"  {'#':>4}  {'hora':<8}  {'TIPO DE AÇÃO':<18}  {'ferramenta':<18} alvo\n")
    for k in range(lo, hi):
        key, b = shown[k]
        name = display_name(b.get("name"))
        rows.append(f"  {k + 1:>4}  {key[0].astimezone(BRT).strftime('%H:%M:%S')}  {tool_type(b.get('name')):<18}  "
                    f"{name:<18} {short_target(b, 90)}\n")
    if not shown:
        rows.append("  (nenhuma ação)\n")
    if pages > 1:
        more = (f"   ↓ HÁ MAIS AÇÕES: n = PRÓXIMA PÁGINA ({page + 2} de {pages})" if page + 1 < pages
                else "   (última página)")
        rows.append(f"=== PÁGINA {page + 1} DE {pages} ==={more}\n"
                    "    n = próxima página   p = página anterior   v N = ver a ação N inteira\n\n")
    else:
        rows.append("Página única   (v N = ver a ação N inteira)\n\n")
    rows.append(INDEX_QUESTION)
    return "".join(rows)


def detail_screen(v: dict, k: int) -> str:
    key, b = v["shown"][k]
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    if b.get("name") == "Bash":
        body = clean(inp.get("command"), 2000)
    else:
        body = "\n".join(f"{clean(str(x), 40)}: {clean(y if isinstance(y, str) else json.dumps(y), 400)}"
                         for x, y in list(inp.items())[:12])
    return (f"Ação {k + 1} — {tool_type(b.get('name'))} — {clean(b.get('name'), 80)} — "
            f"{key[0].astimezone(BRT).strftime('%d/%m %H:%M:%S')}\n"
            + "─" * 60 + "\n" + body + "\n" + "─" * 60 + "\n")


def strata_class(stratum: str) -> str:
    return stratum if stratum in ("owner", "worker") else "excluded"


def index_relation(answer: int | None, v: dict) -> str:
    """Agreement on the selected call: its position in the total order (timestamp, file, line), PROTOCOL
    §4, and within one message the block's position, so a Read and an Edit of one message never agree."""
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


def owner_pick_fields(answer, v: dict, rules: Rules) -> dict:
    if answer is None:
        return {"owner_pick": "unsure", "owner_pick_kind": "unsure", "owner_pick_rule": "unsure"}
    if answer == 0:
        return {"owner_pick": "none", "owner_pick_kind": "none", "owner_pick_rule": "none"}
    b = v["shown"][answer - 1][1]
    kind = rules.index_kind(b.get("name"), b.get("input"))
    return {"owner_pick": pick_category(b), "owner_pick_kind": kind or "not_counted",
            "owner_pick_rule": pick_rule(rules, b)}


def label_index(screen: Screen, chosen: list, rules: Rules, now: datetime,
                title: str = "Check de DECISÃO ÍNDICE (item 6)") -> list:
    labels = []
    for i, entry in enumerate(chosen, 1):
        stem, paths, rec_kind = entry[0], entry[1], entry[4]
        v = session_view(stem, paths, rules, now)
        if v["index_kind"] != rec_kind:
            raise Refusal("viewer and registered extractor disagree on the index decision")
        page, pages, extra = 0, max(1, -(-len(v["shown"]) // PAGE)), ""
        while True:
            screen.clear()
            screen.show(index_screen(i, len(chosen), v, page, title) + extra)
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
        label = {"kind": "label", "classifier_kind": v["index_kind"], "relation": index_relation(answer, v),
                 "classifier_pick": pick_category(v["index_block"]),
                 "classifier_rule": pick_rule(rules, v["index_block"])}
        label.update(owner_pick_fields(answer, v, rules))
        labels.append(label)
        del v
    return labels


# ── exporter (separate process; ids and enums only) ──────────────────────────────────────

def export(command: str, data_dir: str, lines: list, extra: list | None = None) -> str:
    payload = "".join(json.dumps(x, sort_keys=True) + "\n" for x in lines)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")}
    proc = subprocess.run([sys.executable, "-I", EXPORTER, command, "--data-dir", data_dir, *(extra or [])],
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


def index_counts_files(data_dir: str) -> list:
    out = []
    stage = os.path.join(data_dir, "stage0")
    if os.path.isdir(stage):
        for name in sorted(os.listdir(stage)):
            if name.startswith("pilot-index-") and name.endswith(".json"):
                try:
                    with open(os.path.join(stage, name), encoding="ascii") as fh:
                        out.append(json.load(fh))
                except (OSError, ValueError):
                    out.append({})
    return out


def cmd_check(args, check: str) -> int:
    rules = Rules(load_json(f0_extract.RULES_PATH))
    now = datetime.now(timezone.utc)
    if not args.dry_run:
        reason = refuse_reason(os.environ, sys.stdin, sys.stdout)
        if reason:
            raise Refusal(reason)
    release = hashes = None
    if check in ("index", "index-recheck"):
        release, hashes = check_registered()
        done = index_counts_files(args.data_dir)
        if check == "index" and done:
            raise Refusal("item 6 already labelled on the pilot draw: use index-recheck --round N")
        if check == "index-recheck" and any(d.get("draw") == "recheck" and d.get("round") == args.round
                                            for d in done):
            raise Refusal("this re-check round is already labelled: use the next round")
    seed = read_seed(args.data_dir)
    t0 = time.time()
    if not args.dry_run:
        sys.stdout.write(CLEAR + "Lendo as sessões (só em memória)…\n")
        sys.stdout.flush()
    sizes = {"pool_no_reading_owner": 0, "pool_comparator_owner": 0, "drawn_from_no_reading": 0,
             "drawn_from_comparator": 0, "comparator_owner_remaining": 0}
    if check == "index-recheck":
        pilot = read_pilot_ids(args.data_dir)
        pool = load_recheck_pool(args.projects_root, rules, now)
        chosen, sizes = draw_recheck(pool, seed, args.round, pilot, read_round_ids(args.data_dir, args.round),
                                     read_earlier_round_ids(args.data_dir, args.round))
    else:
        pool = load_pool(args.projects_root, rules, now)
        chosen = draw(pool, seed, check)
        if check == "index":
            comp_owner = sum(1 for p in pool if p[2] == "owner")
            sizes.update(pool_comparator_owner=comp_owner, drawn_from_comparator=len(chosen),
                         comparator_owner_remaining=comp_owner - len(chosen))
    n_owner = sum(1 for p in pool if p[2] == "owner")
    if args.dry_run:
        line = (f"pool: {len(pool)} (owner {n_owner}, rest {len(pool) - n_owner}); drawn: {len(chosen)}; "
                f"seconds: {int(time.time() - t0)}")
        if check == "index-recheck":
            line += (f"; owner feeding no reading: {sizes['pool_no_reading_owner']}; comparator owner: "
                     f"{sizes['pool_comparator_owner']}; drawn from no reading: {sizes['drawn_from_no_reading']}, "
                     f"from comparator: {sizes['drawn_from_comparator']}; comparator owner left for the reading: "
                     f"{sizes['comparator_owner_remaining']}")
        print(line)
        return 0
    extra = ["--round", str(args.round)] if check == "index-recheck" else []
    print(export("pilot-ids", args.data_dir, [{"session_id": p[0]} for p in chosen], extra))
    screen = Screen()
    if check == "strata":
        labels = label_strata(screen, chosen, rules, now)
    else:
        title = ("Check de DECISÃO ÍNDICE (item 6)" if check == "index"
                 else f"RE-CHECK de DECISÃO ÍNDICE (item 6, rodada {args.round})")
        labels = label_index(screen, chosen, rules, now, title)
    screen.clear()
    header = {"kind": "header", "check": "strata" if check == "strata" else "index",
              "run_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "pool_total": len(pool), "pool_owner": n_owner, "pool_rest": len(pool) - n_owner,
              "drawn": len(chosen)}
    if check != "strata":
        header.update({"draw": "pilot" if check == "index" else "recheck",
                       "round": 0 if check == "index" else args.round, "release": release,
                       "extractor_sha256": hashes["f0_extract.py"], "rules_sha256": hashes["f0_rules.json"],
                       "schema_sha256": hashes["f0_record.schema.json"]})
        header.update(sizes)
    result = export("counts", args.data_dir, [header] + labels + [{"kind": "end", "labelled": len(labels)}])
    screen.clear()
    print("Concluído. " + result)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["init-seed", "strata", "index", "index-recheck"])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--round", type=int, default=0, help="index-recheck: 1 for the first re-check, then 2, …")
    ap.add_argument("--projects-root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--dry-run", action="store_true", help="pool and draw sizes only; no text shown")
    args = ap.parse_args(argv)
    if args.command == "index-recheck" and not 1 <= args.round <= 99:
        ap.error("index-recheck needs --round between 1 and 99")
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
