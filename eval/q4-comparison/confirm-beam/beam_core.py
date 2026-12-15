"""Core of the BEAM confirmation study (PROTOCOL.md v2.1, §2): text normalization of the independence
audit, the generator-marker sanitizer, the recursive `source_chat_ids` grammar, the canonical message
stream and the B / C file layouts. Pure functions, no I/O beyond reading the pinned parquet files
(pyarrow is imported lazily, only by `load_split`).

Nothing written by `store_inputs` carries a message id, a `index`, a `question_type`, a `time_anchor`
or any generator field: the files hold `<role>: <eligible content>` lines and the names are opaque
seeded keys derived from (seed, store, position in the stream).
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field

REPO = "Mohammadta/BEAM"
SPLITS = ("100K", "500K", "1M")
SPLIT_FILES = {s: f"data/{s}-00000-of-00001.parquet" for s in SPLITS}
EXPECTED_CONVERSATIONS = {"100K": 20, "500K": 35, "1M": 35}

# ---------------------------------------------------------------------------------------------------
# §2 audit normalization


def normalize(text: str) -> str:
    """Unicode NFKC, lower-case, whitespace collapsed (and trimmed)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).lower()).strip()


def words(norm: str) -> list[str]:
    """Words of a normalized text: split on \\W+, empty pieces dropped."""
    return [w for w in re.split(r"\W+", norm) if w]


def norm_sha(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------------
# §2 sanitizer: one rule only

MARKER = re.compile(r"\s*->->\s*(\d+),(\d+)\s*$")


def sanitize(content: str, index) -> tuple[str, str | None]:
    """Remove a terminal generator marker. Returns (sanitized content, kind) with kind "own" when the
    two numbers equal the message's own structured `index`, "divergent" when they do not (index absent
    or different; also removed, counted separately) and None when there is no terminal marker."""
    m = MARKER.search(content)
    if not m:
        return content, None
    own = index is not None and f"{m.group(1)},{m.group(2)}" == str(index).replace(" ", "")
    return content[: m.start()], ("own" if own else "divergent")


def eligible(sanitized: str) -> str:
    """Eligible content (§4): the sanitized content with CRLF and CR normalized to \\n."""
    return sanitized.replace("\r\n", "\n").replace("\r", "\n")


# ---------------------------------------------------------------------------------------------------
# §2 gold grammar

DICT_KEYS = frozenset({"first_statement", "second_statement", "first_event", "second_event", "original_info", "updated_info"})
ABSENT = object()  # the question has no `source_chat_ids` key


class UnknownShape(Exception):
    """Unknown shape or key: the manifest build stops for review before any search."""


def parse_gold(value) -> list[int]:
    """Expand `source_chat_ids` by the frozen recursive grammar into the list of ids in order of
    appearance (duplicates kept; the caller collapses them). Raises UnknownShape otherwise."""
    if value is ABSENT:
        raise UnknownShape("source_chat_ids absent")
    if isinstance(value, bool):
        raise UnknownShape("bool is not an id")
    if isinstance(value, int):
        return [value]
    if isinstance(value, list):
        out: list[int] = []
        for v in value:
            out.extend(parse_gold(v))
        return out
    if isinstance(value, str):
        lit = None
        try:
            lit = json.loads(value)
        except (ValueError, TypeError):
            try:
                lit = ast.literal_eval(value)
            except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                raise UnknownShape(f"string that is not a list literal: {value[:60]!r}")
        if not isinstance(lit, list):
            raise UnknownShape(f"string literal of type {type(lit).__name__}, not a list")
        return parse_gold(lit)
    if isinstance(value, dict):
        bad = [k for k in value if k not in DICT_KEYS]
        if bad:
            raise UnknownShape(f"unknown dict key(s) {sorted(map(str, bad))}")
        out = []
        for k in value:  # insertion order of the source
            out.extend(parse_gold(value[k]))
        return out
    raise UnknownShape(f"value of type {type(value).__name__}")


def distinct(ids: list[int]) -> list[int]:
    seen, out = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


# ---------------------------------------------------------------------------------------------------
# canonical stream


@dataclass
class Message:
    block: int
    order: int  # position inside the block
    pos: int  # position in the whole stream
    role: str
    content: str  # eligible content: redact(sanitized, line-normalized content) (§4, §12 Amendment 1)
    # scorer-only fields (never written into a store):
    msg_id: int | None = None
    index: str | None = None
    marker: str | None = None
    raw: str | None = None  # sanitized, line-normalized content before redaction (what the files carry)
    redactions: int = 0  # replacements made by the package's redact() on `raw`
    kinds: tuple = ()


@dataclass
class Stream:
    messages: list[Message]
    counts: dict = field(default_factory=dict)


def canonical_stream(chat: list[list[dict]], redactor=None) -> Stream:
    """One stream per conversation: block index, order, role, eligible content. Counts marker removals
    by kind and the `time_anchor` structure (not ingested in either arm).

    `redactor` (redaction.PackageRedactor of the pinned package) makes each message's eligible content
    redact(sanitized, line-normalized content), §12 Amendment 1; `raw` keeps the unredacted text that the
    store files carry. Without a redactor, eligible content = raw (tests; the independence audit)."""
    msgs: list[Message] = []
    c = {"marker_own": 0, "marker_divergent": 0, "anchor_blocks_absent": 0, "anchor_blocks_multiple": 0,
         "anchor_blocks_divergent": 0, "messages": 0, "blocks": len(chat)}
    pos = 0
    for b, block in enumerate(chat):
        anchors = []
        for o, m in enumerate(block):
            text, kind = sanitize(m["content"], m.get("index"))
            if kind:
                c[f"marker_{kind}"] += 1
            if m.get("time_anchor") is not None:
                anchors.append(m["time_anchor"])
            msgs.append(Message(block=b, order=o, pos=pos, role=m["role"], content=eligible(text),
                                msg_id=m.get("id"), index=m.get("index"), marker=kind))
            pos += 1
        if not anchors:
            c["anchor_blocks_absent"] += 1
        if len(anchors) > 1:
            c["anchor_blocks_multiple"] += 1
        if len(set(anchors)) > 1:
            c["anchor_blocks_divergent"] += 1
    c["messages"] = len(msgs)
    for m in msgs:
        m.raw = m.content
    if redactor is not None:
        for m, r in zip(msgs, redactor([m.raw for m in msgs]), strict=True):
            m.content, m.redactions, m.kinds = r["text"], r["count"], tuple(r["kinds"])
    c["redacted_messages"] = sum(1 for m in msgs if m.redactions)
    c["redaction_markers"] = sum(m.redactions for m in msgs)
    return Stream(msgs, c)


# ---------------------------------------------------------------------------------------------------
# B and C layouts


def opaque_key(seed: str, *parts) -> str:
    return hashlib.sha256(("\x1f".join([seed, *map(str, parts)])).encode("utf-8")).hexdigest()[:12]


def line(m: Message) -> str:
    """The line the store file carries: role and the UNREDACTED content (the package redacts at ingest)."""
    return f"{m.role}: {m.raw if m.raw is not None else m.content}"


def eligible_line(m: Message) -> str:
    """The same line in eligible-content coordinates (redacted content)."""
    return f"{m.role}: {m.content}"


def files_for(stream: Stream, arm_store: str, seed: str, store_key: str) -> list[dict]:
    """The files of a store, in ingest order. Each: key, text (what the ingest receives: unredacted lines),
    eligible_text (the same layout rebuilt from the redacted contents, which the package must persist,
    §12 Amendment 1) and the layout (message pos -> offset of its eligible content inside eligible_text).
    arm_store "B": one file per block, the block's lines joined by \\n; "C": one file per message. Every
    file ends with \\n."""
    groups: list[list[Message]] = []
    if arm_store == "B":
        cur: list[Message] = []
        last = None
        for m in stream.messages:
            if last is not None and m.block != last:
                groups.append(cur)
                cur = []
            cur.append(m)
            last = m.block
        if cur:
            groups.append(cur)
    elif arm_store == "C":
        groups = [[m] for m in stream.messages]
    else:
        raise ValueError(arm_store)
    out = []
    for i, g in enumerate(groups):
        parts, eparts, layout, off = [], [], [], 0
        for m in g:
            el = eligible_line(m)
            layout.append({"pos": m.pos, "start": off + len(m.role) + 2, "length": len(m.content)})
            parts.append(line(m))
            eparts.append(el)
            off += len(el) + 1
        out.append({"key": opaque_key(seed, store_key, arm_store, i), "text": "\n".join(parts) + "\n",
                    "eligible_text": "\n".join(eparts) + "\n", "layout": layout})
    return out


# ---------------------------------------------------------------------------------------------------
# data loading (research host; pyarrow lazily)


def load_split(path) -> list[dict]:
    import pyarrow.parquet as pq  # noqa: PLC0415

    return pq.read_table(str(path)).to_pylist()


def probing(row: dict) -> dict:
    """`probing_questions` is a Python literal string: question type -> list of questions."""
    v = row["probing_questions"]
    return ast.literal_eval(v) if isinstance(v, str) else v
