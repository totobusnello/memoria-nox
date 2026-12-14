#!/usr/bin/env python3
"""F0 per-session extractor F4-v4, PROTOCOL.md v2.3 §2-§4, §6 and §8 (Amendment 2). Standard library only.

F4-v2 is the conformity correction of F4-v1 (frozen, byte for byte, in `f4-v1/`; PROTOCOL §9.2).
F4-v3 corrects F4-v2's index-decision predicate after stage 0 item 6 failed (1 of 20): context-mode
tools are not MCP writes and the closed Bash list is widened and narrowed as PROTOCOL §4 declares
(F4-v2 frozen, byte for byte, in `f4-v2/`; PROTOCOL §9.2, §12).
F4-v4 implements Amendment 2 (PROTOCOL §4, §12) after the item-6 re-check failed (2 of 20): the
PRIMARY index decision is the first own Edit, Write, MultiEdit, NotebookEdit, Agent or Task within the
horizon (`index_kind` and its bound fields); F4-v3's predicate, unchanged, is kept as the SECONDARY
broad index decision (`index_kind_broad` and its `_broad` fields), a sensitivity reading only. Nothing
else changes (F4-v3 frozen, byte for byte, in `f4-v3/`).
`extract` refuses before opening any source unless every stage-0 item passes and a trace-preflight
pass receipt exists from the same UTC day (PROTOCOL §3, §8; `stage0_checks.extraction_gate`).
Reads Claude Code transcripts and nox-mem MCP connection logs IN MEMORY and writes one
closed-schema record per session started in one period. No field of the record can hold
text from the sources: every field is an enum, integer, boolean, UUID or UTC second, and
each record is validated against `f0_record.schema.json` before anything is written.

Nothing aggregate is computed or printed. stdout carries exactly:
    records written: <N>
    sha256: <hex of the records file>
    copy: verified                       (only with --copy-to)
Errors print `error: <ExceptionClass> at <stage>` on stderr, never a message or a value; a
schema error adds `: <field path>: <rule>`, both built from schema names, never from data.

    f0_extract.py freeze-digest --data-dir DIR
    f0_extract.py extract --period comparator --data-dir DIR [--copy-to DIR2]
"""
from __future__ import annotations

import argparse
import bisect
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "f0_rules.json")
SCHEMA_PATH = os.path.join(HERE, "f0_record.schema.json")
DIGEST_FILE = "expected-t2.sha256"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


class SchemaError(Exception):
    """Carries a field path and a rule name; never the rejected value."""


class Refusal(Exception):
    """A precondition failed; the message is a fixed phrase chosen here, never source data."""


# ── small helpers ────────────────────────────────────────────────────────────────────────

def mtime_utc(path: str) -> datetime | None:
    try:
        return datetime.fromtimestamp(os.path.getmtime(path), timezone.utc)
    except OSError:
        return None


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_ts(value) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def fmt_ts(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def ensure_private_dir(path: str) -> None:
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)


def _write_temp(tmp: str, data: bytes) -> None:
    """Write every byte to a new 0600 file, fsync, and check its size; remove it on any failure."""
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        view, done = memoryview(data), 0
        while done < len(data):
            n = os.write(fd, view[done:])
            if n <= 0:
                raise OSError("short write")
            done += n
        os.fsync(fd)
        if os.fstat(fd).st_size != len(data):
            raise OSError("size mismatch")
    except BaseException:
        os.close(fd)
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    os.close(fd)
    os.chmod(tmp, 0o600)


def write_private(path: str, data: bytes) -> None:
    """Full write to a temporary name, then rename: an abrupt stop leaves nothing under `path`."""
    tmp = path + ".tmp"
    _write_temp(tmp, data)
    os.replace(tmp, path)


def copy_verified(src: str, dst: str) -> None:
    """Second copy (PROTOCOL §8): temporary 0600 file in the destination, sha256 recomputed there
    and compared with the source before the rename; a mismatch leaves no file under either name."""
    if os.path.exists(dst):
        raise Refusal("copy target already exists")
    with open(src, "rb") as fh:
        data = fh.read()
    want = sha256_file(src)
    tmp = dst + ".tmp"
    _write_temp(tmp, data)
    if sha256_file(tmp) != want:
        os.unlink(tmp)
        raise Refusal("copy differs from the source")
    os.replace(tmp, dst)


# ── closed-schema validation (the subset the schema uses) ────────────────────────────────

_TYPES = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
    "null": lambda v: v is None,
}


def validate(value, schema: dict, path: str = "record") -> None:
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        if not any(_TYPES[t](value) for t in types):
            raise SchemaError(f"{path}: type")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: enum")
    if value is None:
        return
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        raise SchemaError(f"{path}: pattern")
    if _TYPES["integer"](value) and "minimum" in schema and value < schema["minimum"]:
        raise SchemaError(f"{path}: minimum")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            validate(item, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    raise SchemaError(f"{path}: additionalProperties")
        for key in schema.get("required", []):
            if key not in value:
                raise SchemaError(f"{path}.{key}: required")
        for key, sub in props.items():
            if key in value:
                validate(value[key], sub, f"{path}.{key}")


# ── reading sources ──────────────────────────────────────────────────────────────────────

def iter_lines(path: str):
    """Yield (parsed record or None) per line; unparseable lines yield None."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except ValueError:
                yield None
                continue
            yield rec if isinstance(rec, dict) else None


def first_own_timestamp(path: str, stem: str) -> datetime | None:
    """First timestamped own line of one file; used only by freeze-digest, which ran once under
    F4-v1 and refuses to overwrite (PROTOCOL v2.2 §2.5). `extract` uses Session.start."""
    for rec in iter_lines(path):
        if rec is None:
            continue
        sid = rec.get("sessionId")
        if sid is not None and sid != stem:
            continue
        ts = parse_ts(rec.get("timestamp"))
        if ts is not None:
            return ts
    return None


def top_level_files(projects_root: str) -> dict[str, list[str]]:
    """Group top-level transcripts by session id (file stem); one root on the Mac."""
    groups: dict[str, list[str]] = {}
    for path in glob.glob(os.path.join(projects_root, "*", "*.jsonl")):
        stem = os.path.basename(path)[: -len(".jsonl")]
        if UUID_RE.match(stem):
            groups.setdefault(stem, []).append(path)
    return groups


def subagent_files(path: str, stem: str) -> list[str]:
    return sorted(glob.glob(os.path.join(os.path.dirname(path), stem, "subagents", "*.jsonl")))


def load_mcp_connections(mcp_glob: str, prefixes: list[str]):
    """sessionId -> (sorted connection times, first line time, first cwd). Reads closed prefixes only."""
    out: dict[str, dict] = {}
    for path in glob.glob(mcp_glob):
        for rec in iter_lines(path):
            if rec is None:
                continue
            sid = rec.get("sessionId")
            if not isinstance(sid, str) or not UUID_RE.match(sid):
                continue
            ts = parse_ts(rec.get("timestamp"))
            if ts is None:
                continue
            entry = out.setdefault(sid, {"conn": [], "first": ts, "cwd": None})
            if ts < entry["first"]:
                entry["first"] = ts
            if entry["cwd"] is None and isinstance(rec.get("cwd"), str):
                entry["cwd"] = rec["cwd"]
            debug = rec.get("debug")
            if isinstance(debug, str) and any(debug.startswith(p) for p in prefixes):
                entry["conn"].append(ts)
    for entry in out.values():
        entry["conn"].sort()
    return out


# ── classification ───────────────────────────────────────────────────────────────────────

class Rules:
    def __init__(self, raw: dict):
        self.raw = raw
        self.periods = {k: (parse_ts(a), parse_ts(b)) for k, (a, b) in raw["periods"].items()}
        cmd = raw["bash_command_position"]
        self.bash_patterns = [re.compile(p.replace("{CMD}", cmd), re.MULTILINE)
                              for p in raw["bash_mutating_patterns"]]
        self.result_line = re.compile(raw["result_line_pattern"], re.MULTILINE)
        self.horizon = timedelta(hours=raw["horizon_hours"])

    def period_of(self, ts: datetime) -> str | None:
        for name, (a, b) in self.periods.items():
            if a <= ts < b:
                return name
        return None

    def cwd_class(self, cwd) -> str:
        if not isinstance(cwd, str) or not cwd:
            return "missing"
        if any(cwd.startswith(p) for p in self.raw["tmp_cwd_prefixes"]):
            return "tmp"
        if self.raw["eval_cwd_substring"] in cwd:
            return "skill_eval"
        return "other"

    def nox_tool(self, name) -> str | None:
        prefix = self.raw["nox_tool_prefix"]
        if isinstance(name, str) and name.startswith(prefix):
            return name[len(prefix):]
        return None

    def index_kind(self, name, tool_input) -> str | None:
        """PRIMARY index decision (Amendment 2, PROTOCOL §4): (a) Edit, Write, MultiEdit or NotebookEdit;
        (b) Agent or Task. No Bash command and no MCP tool counts here."""
        if not isinstance(name, str) or self.nox_tool(name) is not None:
            return None
        if name in self.raw["edit_tools"]:
            return "edit"
        if name in self.raw["agent_tools"]:
            return "agent"
        return None

    def index_kind_broad(self, name, tool_input) -> str | None:
        """SECONDARY broad index decision (Amendment 2): F4-v3's (a)-(d) predicate, unchanged; read only
        as the P_timely_broad sensitivity, never in §10's regions."""
        if not isinstance(name, str) or self.nox_tool(name) is not None:
            return None
        if name in self.raw["edit_tools"]:
            return "edit"
        if name in self.raw["agent_tools"]:
            return "agent"
        if name in self.raw["bash_tools"]:
            cmd = tool_input.get("command") if isinstance(tool_input, dict) else None
            if isinstance(cmd, str) and any(p.search(cmd) for p in self.bash_patterns):
                return "bash_mutating"
            return None
        if name.startswith("mcp__"):
            parts = name.split("__")
            if len(parts) >= 3:
                server, tool = parts[1], "__".join(parts[2:])
                if server == self.raw["nox_server_name"]:
                    return None
                # F4-v3: context-mode tools run sandboxed analysis or search an index; never an MCP
                # write, even when the name carries a write token (`ctx_execute`; PROTOCOL §4, §12)
                if any(rule["server_contains"] in server and tool.startswith(rule["tool_prefix"])
                       for rule in self.raw["mcp_never_write"]):
                    return None
                spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", tool)
                tokens = {t.lower() for t in re.split(r"[\s_\-.]+", spaced) if t}
                if tokens & set(self.raw["mcp_write_tokens"]):
                    return "mcp_write"
        return None


def result_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return "\n".join(parts)
    return ""


def rule1108_chars(content) -> int:
    """The 2026-11-08 measure.py size: len(str) or len(json.dumps(non-str))."""
    if isinstance(content, str):
        return len(content)
    return len(json.dumps(content))


def is_prompt(rec: dict) -> bool:
    if rec.get("type") != "user" or rec.get("isMeta") or rec.get("isSidechain"):
        return False
    msg = rec.get("message")
    if not isinstance(msg, dict):
        return False
    content = msg.get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        kinds = {b.get("type") for b in content if isinstance(b, dict)}
        return "tool_result" not in kinds and bool(kinds & {"text", "image"})
    return False


def block_digest(delta: dict, prefix: str):
    blocks = delta.get("addedBlocks")
    for block in blocks if isinstance(blocks, list) else []:
        if isinstance(block, str) and block.startswith(prefix):
            return hashlib.sha256(block.encode("utf-8")).hexdigest(), len(block)
    return None, None


class Session:
    """All own records of one session, in a total order (timestamp, file, line)."""

    def __init__(self, stem: str, paths: list[str], rules: Rules, expected: str, conns: list[datetime],
                 run_time: datetime):
        self.stem, self.paths, self.rules, self.expected = stem, paths, rules, expected
        self.conns, self.run_time = conns, run_time
        self.bad_lines = 0
        self.events = []  # (ts, file_idx, line_idx, rec)
        self.rule1108 = {"asst": 0, "side": False, "cwd": None, "searches": 0, "chars": 0}
        self.seen_uuids = set()
        nox_ids_1108 = set()
        for fi, path in enumerate(sorted(paths)):
            for li, rec in enumerate(iter_lines(path)):
                if rec is None:
                    self.bad_lines += 1
                    continue
                sid = rec.get("sessionId")
                if sid is not None and sid != stem:
                    continue  # carried-over history of another session
                uid = rec.get("uuid")
                if isinstance(uid, str):
                    if uid in self.seen_uuids:
                        continue
                    self.seen_uuids.add(uid)
                # F4-v2: the 2026-11-08 unit reads the session's own, deduplicated records
                # (F4-v1 ran this before both filters; PROTOCOL v2.2 §2.2, Kimi round 3)
                self._rule1108(rec, nox_ids_1108)
                ts = parse_ts(rec.get("timestamp"))
                if ts is not None:
                    self.events.append((ts, fi, li, rec))
        self.events.sort(key=lambda e: (e[0], e[1], e[2]))
        # F4-v2: start = earliest timestamp among the session's own records outside sidechains
        # (PROTOCOL v2.2 §2.1, Codex round 3, 2); only a session with no such record falls back
        # to its earliest own record, and it has no prompt, so it is excluded either way.
        main = [e[0] for e in self.events if not e[3].get("isSidechain")]
        if main:
            self.start = min(main)
        else:
            self.start = self.events[0][0] if self.events else None

    def _rule1108(self, rec: dict, nox_ids: set) -> None:
        r = self.rule1108
        if rec.get("isSidechain"):
            r["side"] = True
        if not r["cwd"] and isinstance(rec.get("cwd"), str):
            r["cwd"] = rec["cwd"]
        msg = rec.get("message")
        if not isinstance(msg, dict):
            return
        if rec.get("type") == "assistant":
            r["asst"] += 1
        content = msg.get("content")
        if not isinstance(content, list):
            return
        prefix = self.rules.raw["nox_tool_prefix"]
        search = prefix + self.rules.raw["nox_search_tool"]
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and str(b.get("name", "")).startswith(prefix):
                nox_ids.add(b.get("id"))
                if b.get("name") == search:
                    r["searches"] += 1
            if b.get("type") == "tool_result" and b.get("tool_use_id") in nox_ids:
                r["chars"] += rule1108_chars(b.get("content"))

    # exposure ------------------------------------------------------------------------------
    def _delta_index(self):
        """Own instruction deltas in order, with the nox-mem state after each one."""
        if hasattr(self, "_dkeys"):
            return
        name = self.rules.raw["nox_server_name"]
        self._dkeys, self._dstates = [], []
        state = "none"
        for ts, fi, li, rec in self.events:
            if rec.get("type") != "attachment" or rec.get("isSidechain"):
                continue
            att = rec.get("attachment")
            if not (isinstance(att, dict) and att.get("type") == "mcp_instructions_delta"):
                continue
            removed = att.get("removedNames") if isinstance(att.get("removedNames"), list) else []
            added = att.get("addedNames") if isinstance(att.get("addedNames"), list) else []
            if name in removed:
                state = "removed"
            if name in added:
                digest, _ = block_digest(att, self.rules.raw["block_prefix"])
                state = "expected" if digest == self.expected else "other"
            self._dkeys.append((ts, fi, li))
            self._dstates.append(state)

    def deltas_before(self, key) -> int:
        self._delta_index()
        return bisect.bisect_left(self._dkeys, key)

    def exposure_at(self, key) -> str:
        """Class of what the client had injected just before `key` (PROTOCOL v2.2 §2.4)."""
        if not any(c <= key[0] for c in self.conns):
            return "unknown"
        n = self.deltas_before(key)
        if n == 0:
            return "unknown"
        state = self._dstates[n - 1]
        return {"expected": "verified", "other": "other_digest"}.get(state, "absent")

    # the record ------------------------------------------------------------------------------
    def record(self, period: str) -> dict:
        R = self.rules.raw
        horizon_end = self.start + self.rules.horizon
        in_h = [e for e in self.events if e[0] < horizon_end]
        own = [e for e in in_h if not e[3].get("isSidechain")]

        # F4-v2: prospective eligibility reads only the session's own initial metadata: its
        # non-sidechain records up to and including the first prompt (up to the horizon's end
        # when there is no prompt). A later record can never move a session in or out
        # (PROTOCOL v2.2 §2.2, Codex round 3, 2).
        p_idx = next((i for i, e in enumerate(own) if is_prompt(e[3])), None)
        meta = own[: p_idx + 1] if p_idx is not None else own
        version = next((e[3]["version"] for e in meta if isinstance(e[3].get("version"), str)), None)
        if version is not None and not re.match(r"^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$", version):
            version = None
        ep = next((e[3]["entrypoint"] for e in meta if isinstance(e[3].get("entrypoint"), str)), None)
        ep_class = "missing" if ep is None else (ep if ep in R["known_entrypoints"] else "other")
        cwd = next((e[3]["cwd"] for e in meta if isinstance(e[3].get("cwd"), str) and e[3]["cwd"]), None)
        cwd_class = self.rules.cwd_class(cwd)

        prompt = own[p_idx][3] if p_idx is not None else None
        if prompt is not None:
            prompt = {k: v for k, v in prompt.items() if isinstance(v, (str, bool, int, float, type(None)))}
        exclusion, stratum = "none", None
        if ep in R["excluded_entrypoints"]:
            exclusion = "sdk_cli"
        elif prompt is not None and (any(prompt.get(f) for f in R["scheduled_fields"])
                                     or prompt.get("turnOrigin") in R["scheduled_turn_origins"]):
            exclusion = "scheduled"
        elif cwd_class in ("tmp", "skill_eval"):
            exclusion = "tmp_or_eval_cwd"
        elif prompt is None:
            exclusion = "no_first_prompt"
        if exclusion == "none":
            if prompt.get("agentName"):
                stratum = "worker"
            elif (prompt.get("promptSource") in R["owner_prompt_sources"]
                  or prompt.get("turnOrigin") in R["owner_turn_origins"]):
                stratum = "owner"
            else:
                exclusion = "no_class"
        if stratum is None:
            stratum = "excluded"

        # tool uses and results of the session itself, within the horizon
        uses, results = [], {}
        per_msg: dict[str, list[int]] = {}
        for ts, fi, li, rec in own:
            msg = rec.get("message")
            if not isinstance(msg, dict):
                continue
            content = msg.get("content")
            if rec.get("type") == "assistant":
                mid = msg.get("id")
                usage = msg.get("usage")
                if isinstance(mid, str):
                    row = per_msg.setdefault(mid, [0, 0, 0, 0])
                    if isinstance(usage, dict):  # a split message repeats its usage: keep the max
                        for i, k in enumerate(("input_tokens", "cache_creation_input_tokens",
                                               "cache_read_input_tokens", "output_tokens")):
                            v = usage.get(k)
                            if isinstance(v, int) and not isinstance(v, bool) and v > row[i]:
                                row[i] = v
                if isinstance(content, list):
                    for b in content:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            uses.append(((ts, fi, li), b))
            elif rec.get("type") == "user" and isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        tid = b.get("tool_use_id")
                        if isinstance(tid, str) and tid not in results:
                            results[tid] = ((ts, fi, li), b)

        # Amendment 2 (F4-v4): the PRIMARY index decision is the first own edit or agent tool use; the
        # broad one is F4-v3's (a)-(d) predicate, unchanged, a sensitivity reading only. Every primary
        # kind is also a broad kind, so the broad decision is never later than the primary one.
        index_key, index_kind = None, "none"
        broad_key, broad_kind = None, "none"
        for key, b in uses:
            if index_key is None:
                kind = self.rules.index_kind(b.get("name"), b.get("input"))
                if kind is not None:
                    index_key, index_kind = key, kind
            if broad_key is None:
                kind = self.rules.index_kind_broad(b.get("name"), b.get("input"))
                if kind is not None:
                    broad_key, broad_kind = key, kind
            if index_key is not None and broad_key is not None:
                break

        s = {"att": 0, "exe": 0, "err": 0, "del": 0, "unp": 0, "lim": 0}
        counts, chars = [], []
        calls = []  # F4-v2: one closed entry per attempted search, so a size stays tied to its call (§6)
        timely = {"att": False, "exe": False, "del": False}
        timely_b = {"att": False, "exe": False, "del": False}  # against the broad index decision
        gets = others = 0
        for key, b in uses:
            tool = self.rules.nox_tool(b.get("name"))
            if tool is None:
                continue
            if tool == R["nox_get_tool"]:
                gets += 1
                continue
            if tool != R["nox_search_tool"]:
                others += 1
                continue
            s["att"] += 1
            explicit = isinstance(b.get("input"), dict) and "limit" in b["input"]
            if explicit:
                s["lim"] += 1
            call = {"limit": "explicit" if explicit else "default", "state": "no_result",
                    "chars": None, "lines": None}
            calls.append(call)
            if index_key is not None and key < index_key:
                timely["att"] = True
            if broad_key is not None and key < broad_key:
                timely_b["att"] = True
            res = results.get(b.get("id"))
            if res is None:
                continue
            rkey, rb = res
            if rb.get("is_error"):
                s["err"] += 1
                call["state"] = "error"
                continue
            s["exe"] += 1
            text = result_text(rb.get("content"))
            chars.append(len(text))
            call["chars"] = len(text)
            n = len(self.rules.result_line.findall(text))
            if n == 0 and text.strip() != R["empty_result_text"]:
                s["unp"] += 1
                call["state"] = "executed_unparsed"
            else:
                counts.append(n)
                call["state"] = "executed"
                call["lines"] = n
            before = index_key is not None and rkey < index_key
            before_b = broad_key is not None and rkey < broad_key
            if before:
                timely["exe"] = True
            if before_b:
                timely_b["exe"] = True
            if n >= 1:
                s["del"] += 1
                if before:
                    timely["del"] = True
                if before_b:
                    timely_b["del"] = True

        tokens = [sum(row[i] for row in per_msg.values()) for i in range(4)]
        # F4-v2: subagent searches counted once per record uuid across the transcript's sidechain
        # records and the subagent files, and once per tool-use id (PROTOCOL v2.2 §2.1, Grok round 3)
        sub_uuids: set = set()
        sub_tools: set = set()
        sub = 0
        search_name = R["nox_tool_prefix"] + R["nox_search_tool"]
        for ts, fi, li, rec in in_h:
            if rec.get("isSidechain"):
                sub += _count_search_uses(rec, search_name, sub_uuids, sub_tools)
        for path in self.paths:
            for spath in subagent_files(path, self.stem):
                for rec in iter_lines(spath):
                    if rec is None:
                        continue
                    ts = parse_ts(rec.get("timestamp"))
                    if ts is not None and ts < horizon_end:
                        sub += _count_search_uses(rec, search_name, sub_uuids, sub_tools)

        deltas_h = sum(1 for e in own if e[3].get("type") == "attachment"
                       and isinstance(e[3].get("attachment"), dict)
                       and e[3]["attachment"].get("type") == "mcp_instructions_delta")

        # exposure at the index decision and over the horizon (acting moments)
        if index_key is None:
            exp_index = "no_index_decision"
        else:
            exp_index = self.exposure_at(index_key)
        exp_index_b = "no_index_decision" if broad_key is None else self.exposure_at(broad_key)
        conns_h = [c for c in self.conns if c < horizon_end]
        if not conns_h or self.deltas_before((horizon_end, -1, -1)) == 0:
            exp_h = "unknown"
        else:
            # F4-v2: no acting moment, no class. F4-v1 substituted the state at the horizon's end
            # here, which §2.4 never allowed (Codex 1, Grok 1, Kimi 1, round 3).
            classes = {self.exposure_at(key) for key, _ in uses if key[0] >= conns_h[0]}
            classes.discard("unknown")
            if "other_digest" in classes:
                exp_h = "other_digest"
            elif classes == {"verified"}:
                exp_h = "verified"
            elif classes == {"absent"}:
                exp_h = "absent"
            elif {"verified", "absent"} <= classes:
                exp_h = "time_varying"
            else:
                exp_h = "unknown"

        r1108 = self.rule1108
        pop = (not r1108["side"] and r1108["asst"] >= 3
               and R["rule1108_exclude_cwd_substring"] not in (r1108["cwd"] or ""))
        timely_out = {k: (v if index_key is not None else None) for k, v in timely.items()}
        timely_b_out = {k: (v if broad_key is not None else None) for k, v in timely_b.items()}
        return {
            "schema_version": "f0-record.v3",
            "record_kind": "session",
            "session_id": self.stem,
            "period": period,
            "start_utc": fmt_ts(self.start),
            "horizon_complete": self.run_time >= horizon_end,
            "files_merged": len(self.paths),
            "client_version": version,
            "entrypoint_class": ep_class,
            "cwd_class": cwd_class,
            "exclusion": exclusion,
            "stratum": stratum,
            "pop_2026_11_08": pop,
            "rule1108_assistant_records": r1108["asst"],
            "rule1108_sidechain": r1108["side"],
            "rule1108_searches": r1108["searches"],
            "rule1108_result_chars": r1108["chars"],
            "assistant_messages": len(per_msg),
            "exposure_at_index": exp_index,
            "exposure_horizon": exp_h,
            "index_kind": index_kind,
            "index_kind_broad": broad_kind,
            "exposure_at_index_broad": exp_index_b,
            "searches_attempted": s["att"],
            "searches_executed": s["exe"],
            "searches_error": s["err"],
            "searches_delivered": s["del"],
            "searches_unparsed": s["unp"],
            "searches_explicit_limit": s["lim"],
            "search_result_counts": counts,
            "search_result_chars": chars,
            "search_calls": calls,
            "instruction_deltas": deltas_h,
            "timely_attempted": timely_out["att"],
            "timely_executed": timely_out["exe"],
            "timely_delivered": timely_out["del"],
            "timely_attempted_broad": timely_b_out["att"],
            "timely_executed_broad": timely_b_out["exe"],
            "timely_delivered_broad": timely_b_out["del"],
            "gets": gets,
            "nox_other_calls": others,
            "subagent_searches": sub,
            "tokens_input": tokens[0],
            "tokens_cache_creation": tokens[1],
            "tokens_cache_read": tokens[2],
            "tokens_output": tokens[3],
            "bad_lines": self.bad_lines,
        }


def _count_search_uses(rec: dict, search_name: str, seen_uuids: set, seen_tools: set) -> int:
    uid = rec.get("uuid")
    if isinstance(uid, str):
        if uid in seen_uuids:
            return 0
        seen_uuids.add(uid)
    msg = rec.get("message")
    if rec.get("type") != "assistant" or not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
        return 0
    n = 0
    for b in msg["content"]:
        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == search_name:
            tid = b.get("id")
            if isinstance(tid, str):
                if tid in seen_tools:
                    continue
                seen_tools.add(tid)
            n += 1
    return n


def lost_record(sid: str, period: str, first: datetime, cwd_class: str) -> dict:
    rec = {k: None for k in load_schema_cached()["required"]}
    rec.update({
        "schema_version": "f0-record.v3", "record_kind": "lost", "session_id": sid, "period": period,
        "start_utc": fmt_ts(first), "files_merged": 0, "cwd_class": cwd_class,
    })
    return rec


_SCHEMA = None


def load_schema_cached() -> dict:
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = load_json(SCHEMA_PATH)
    return _SCHEMA


# ── commands ─────────────────────────────────────────────────────────────────────────────

def check_retention(settings_path: str, minimum: int) -> None:
    if not os.path.exists(settings_path):
        return
    value = load_json(settings_path).get("cleanupPeriodDays")
    if value is not None and (not isinstance(value, int) or value < minimum):
        raise Refusal("retention below the protocol minimum")


def read_expected(data_dir: str) -> str:
    path = os.path.join(data_dir, DIGEST_FILE)
    if not os.path.exists(path):
        raise Refusal("expected digest not frozen")
    with open(path, encoding="ascii", errors="replace") as fh:
        value = fh.read().strip()
    if not HEX64_RE.match(value):
        raise Refusal("expected digest malformed")
    return value


def cmd_freeze(args, rules: Rules) -> int:
    lo, hi = (parse_ts(x) for x in rules.raw["digest_source_window"])
    digests, lengths = set(), set()
    for stem, paths in top_level_files(args.projects_root).items():
        for path in paths:
            mt = mtime_utc(path)
            if mt is None or mt < lo:
                continue
            start = first_own_timestamp(path, stem)
            if start is None or not (lo <= start < hi):
                continue
            for rec in iter_lines(path):
                if rec is None or rec.get("type") != "attachment" or rec.get("isSidechain"):
                    continue
                att = rec.get("attachment")
                if (isinstance(att, dict) and att.get("type") == "mcp_instructions_delta"
                        and rules.raw["nox_server_name"] in (att.get("addedNames") or [])):
                    digest, length = block_digest(att, rules.raw["block_prefix"])
                    if digest is not None:
                        digests.add(digest)
                        lengths.add(length)
    if len(digests) != 1 or lengths != {rules.raw["expected_block_chars"]}:
        raise Refusal("pre-loss client records do not give exactly one block of the expected length")
    ensure_private_dir(args.data_dir)
    target = os.path.join(args.data_dir, DIGEST_FILE)
    if os.path.exists(target):
        raise Refusal("expected digest already frozen")
    write_private(target, (next(iter(digests)) + "\n").encode("ascii"))
    print("expected digest frozen")
    return 0


def check_gate(data_dir: str, now: datetime) -> None:
    """PROTOCOL §3 (stage 0 is fail-closed) and §8 (same-day trace preflight), before any source is
    opened. The check is `stage0_checks.extraction_gate`; if it cannot be loaded, nothing runs."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        import stage0_checks
        reason = stage0_checks.extraction_gate(data_dir, now)
    except Exception:
        raise Refusal("stage-0 gate unavailable: nothing runs")
    if reason:
        raise Refusal(reason)


def cmd_extract(args, rules: Rules) -> int:
    check_gate(args.data_dir, datetime.now(timezone.utc))
    schema = load_schema_cached()
    check_retention(args.settings, rules.raw["min_retention_days"])
    expected = read_expected(args.data_dir)
    period = args.period
    lo, hi = rules.periods[period]
    run_time = parse_ts(args.run_time) if args.run_time else datetime.now(timezone.utc)
    conns = load_mcp_connections(args.mcp_glob, rules.raw["mcp_connection_prefixes"])

    records = []
    groups = top_level_files(args.projects_root)
    for stem, paths in sorted(groups.items()):
        # F4-v2: the mtime shortcut decides whether the GROUP is a candidate; a candidate keeps
        # every file of its session id, so an older file still sets the start, and the period
        # comes from the earliest own timestamp, never from a file's first line (Codex round 3, 2)
        if not any((mtime_utc(p) or lo - timedelta(days=1)) >= lo for p in paths):
            continue
        sess = Session(stem, paths, rules, expected, (conns.get(stem) or {}).get("conn", []), run_time)
        if sess.start is None or not (lo <= sess.start < hi):
            continue
        rec = sess.record(period)
        validate(rec, schema)
        records.append(rec)
    for sid, entry in sorted(conns.items()):
        if sid in groups or not (lo <= entry["first"] < hi):
            continue
        rec = lost_record(sid, period, entry["first"], rules.cwd_class(entry["cwd"]))
        validate(rec, schema)
        records.append(rec)

    records.sort(key=lambda r: (r["start_utc"], r["session_id"]))
    body = "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records)
    ensure_private_dir(args.data_dir)
    stamp = run_time.strftime("%Y%m%dT%H%M%SZ")
    base = f"f0-{period}-{stamp}"
    rec_path = os.path.join(args.data_dir, base + ".jsonl")
    if os.path.exists(rec_path):
        raise Refusal("records file for this run time already exists")
    write_private(rec_path, body.encode("utf-8"))
    digest = sha256_file(rec_path)
    manifest = {
        "manifest_version": "f0-manifest.v2",
        "release": "F4-v4",
        "period": period,
        "run_utc": fmt_ts(run_time),
        "records_written": len(records),
        "records_sha256": digest,
        "extractor_sha256": sha256_file(os.path.abspath(__file__)),
        "schema_sha256": sha256_file(SCHEMA_PATH),
        "rules_sha256": sha256_file(RULES_PATH),
        "horizon_hours": rules.raw["horizon_hours"],
    }
    man_path = os.path.join(args.data_dir, base + ".manifest.json")
    write_private(man_path, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(f"records written: {len(records)}")
    print(f"sha256: {digest}")
    if args.copy_to:
        ensure_private_dir(args.copy_to)
        for src in (rec_path, man_path):
            copy_verified(src, os.path.join(args.copy_to, os.path.basename(src)))
        print("copy: verified")
    return 0


_SCHEMA_MSG = re.compile(r"^record(?:\.[a-z0-9_]+|\[[0-9]+\])*: [A-Za-z]+$")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("freeze-digest", "extract"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", required=True)
        p.add_argument("--projects-root", default=os.path.expanduser("~/.claude/projects"))
    ex = sub.choices["extract"]
    ex.add_argument("--period", required=True, choices=["comparator", "transition", "window", "extension"])
    ex.add_argument("--mcp-glob", default=os.path.expanduser(
        "~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl"))
    ex.add_argument("--settings", default=os.path.expanduser("~/.claude/settings.json"))
    ex.add_argument("--copy-to")
    ex.add_argument("--run-time", help="UTC run instant (tests); default now")
    args = ap.parse_args(argv)
    stage = "rules"
    try:
        rules = Rules(load_json(RULES_PATH))
        stage = args.cmd
        return cmd_freeze(args, rules) if args.cmd == "freeze-digest" else cmd_extract(args, rules)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except SchemaError as exc:  # field path and rule, both schema names (PROTOCOL §8); never the value
        detail = str(exc)
        if not _SCHEMA_MSG.match(detail):
            detail = "unnamed"
        print(f"error: SchemaError at {stage}: {detail}", file=sys.stderr)
        return 2
    except Exception as exc:  # sanitized: class name and stage only, never a message or a value
        print(f"error: {type(exc).__name__} at {stage}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
