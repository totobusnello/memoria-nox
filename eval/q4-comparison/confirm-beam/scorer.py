"""Scorer of the BEAM confirmation study (PROTOCOL.md v2.1 §4). Pure functions; the CLI only reads the
scorer table, the store snapshot (read-only) and result.json files.

Renderer (frozen): the `chunk_text` of each returned result, in order, line endings normalized to \\n,
joined by "\\n\\n", counted in Unicode code points (Python str positions) and cut at the budget. The
separator and anything inside a chunk without an origin (file layout, role prefix, separators the chunker
inserts) consume budget and cover nothing.

Origin map: built here, never by the arms. For each file, its persisted chunks (id order) are aligned with
the file text the driver wrote: every non-whitespace character of a chunk must equal the next
non-whitespace character of the file (the package's chunker only trims and re-joins at whitespace); a chunk
whitespace character maps when it equals the file character at the cursor and is otherwise an inserted
separator with no origin; file whitespace may be skipped. After the last chunk the rest of the file must be
whitespace. Any other difference (e.g. a redaction placeholder) is an integrity failure. A mapped file
position inside a message's eligible-content span gives (message, offset in its eligible content).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

BUDGETS = (2000, 4000, 8000)
STRATA = ((0, 2000, "le2k"), (2001, 4000, "2k-4k"), (4001, math.inf, "gt4k"))


class IntegrityError(Exception):
    pass


# ------------------------------------------------------------------------------------------------------
# origin map


@dataclass
class Interval:
    c_start: int  # half-open interval in chunk_text coordinates
    c_end: int
    msg: int  # message position in the stream
    m_start: int  # offset in the message's eligible content


def align_file(file_text: str, chunks: list[str]) -> list[list[tuple[int, int]]]:
    """Per chunk, the list of (chunk position, file position) pairs that map. Raises IntegrityError."""
    p = 0
    n = len(file_text)
    out = []
    for ci, ct in enumerate(chunks):
        if "\r" in ct:
            raise IntegrityError(f"chunk {ci}: carriage return in chunk_text")
        pairs = []
        for k, c in enumerate(ct):
            while True:
                if p < n and file_text[p] == c:
                    pairs.append((k, p))
                    p += 1
                    break
                if c.isspace():
                    break  # separator inserted by the chunker: no origin
                if p < n and file_text[p].isspace():
                    p += 1
                    continue
                raise IntegrityError(f"chunk {ci} position {k}: {c!r} has no counterpart in the file at {p}")
        out.append(pairs)
    if file_text[p:].strip():
        raise IntegrityError(f"file text after the last chunk is not whitespace ({len(file_text) - p} characters left)")
    return out


def origin_intervals(file_text: str, layout: list[dict], chunks: list[str]) -> list[list[Interval]]:
    """layout: [{pos, start, length}] of the messages in the file (eligible-content spans)."""
    spans = sorted(((l["start"], l["start"] + l["length"], l["pos"]) for l in layout))
    owner = [None] * len(file_text)
    for s, e, pos in spans:
        for i in range(s, e):
            if owner[i] is not None:
                raise IntegrityError("layout spans overlap")
            owner[i] = (pos, i - s)
    res = []
    for pairs in align_file(file_text, chunks):
        ivs: list[Interval] = []
        for k, fp in pairs:
            o = owner[fp]
            if o is None:
                continue
            pos, off = o
            last = ivs[-1] if ivs else None
            if last and last.c_end == k and last.msg == pos and last.m_start + (last.c_end - last.c_start) == off:
                last.c_end = k + 1
            else:
                ivs.append(Interval(k, k + 1, pos, off))
        res.append(ivs)
    return res


def validate_against_content(intervals: list[Interval], chunk_text: str, contents: dict[int, str]) -> None:
    """Character-by-character check of the map against the persisted chunk_text and the eligible content."""
    for iv in intervals:
        a = chunk_text[iv.c_start:iv.c_end]
        b = contents[iv.msg][iv.m_start:iv.m_start + (iv.c_end - iv.c_start)]
        if a != b:
            raise IntegrityError(f"origin map: chunk text differs from message {iv.msg} content")


# ------------------------------------------------------------------------------------------------------
# renderer and coverage


def normalize_newlines(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def render(units: list[str], budget: int) -> list[tuple[int, int, int]]:
    """Context layout: per delivered unit, (unit index, context start, delivered length in code points)."""
    out, pos = [], 0
    for i, t in enumerate(units):
        if i > 0:
            pos += 2  # "\n\n"
        if pos >= budget:
            break
        t = normalize_newlines(t)
        n = min(len(t), budget - pos)
        out.append((i, pos, n))
        pos += len(t)
    return out


def covered(units_intervals: list[list[Interval]], units_text: list[str], budget: int) -> dict[int, set[int]]:
    """message position -> set of covered offsets of its eligible content, inside the budget."""
    cov: dict[int, set[int]] = {}
    for i, _, n in render(units_text, budget):
        for iv in units_intervals[i]:
            e = min(iv.c_end, n)
            if e <= iv.c_start:
                continue
            s = cov.setdefault(iv.msg, set())
            s.update(range(iv.m_start, iv.m_start + (e - iv.c_start)))
    return cov


def stratum(length: int) -> str:
    for lo, hi, name in STRATA:
        if lo <= length <= hi:
            return name
    raise ValueError(length)


def question_metrics(gold: list[int], lengths: dict[int, int], units_intervals, units_text) -> dict:
    """gold: distinct message positions (eligible content non-empty). Returns EC/ER/Hit at each budget,
    message-view nDCG@10, EC@4k per length stratum and the optimistic ER@4k ceiling."""
    if not gold:
        raise ValueError("empty gold reaches the scorer")
    if any(lengths[g] == 0 for g in gold):
        raise ValueError("gold message with empty eligible content reaches the scorer")
    out = {}
    for b in BUDGETS:
        cov = covered(units_intervals, units_text, b)
        frac = {g: len(cov.get(g, ())) / lengths[g] for g in gold}
        tag = f"{b // 1000}k"
        out[f"EC@{tag}"] = sum(frac.values()) / len(gold)
        out[f"ER@{tag}"] = sum(1 for g in gold if frac[g] == 1.0) / len(gold)
        out[f"Hit@{tag}"] = 1.0 if any(frac[g] > 0 for g in gold) else 0.0
        if b == 4000:
            by = {}
            for g in gold:
                by.setdefault(stratum(lengths[g]), []).append(frac[g])
            out["EC@4k_by_stratum"] = {k: sum(v) / len(v) for k, v in sorted(by.items())}
    # message-view nDCG@10 over every returned unit (no budget)
    seen, order = set(), []
    for ivs in units_intervals:
        for iv in sorted(ivs, key=lambda x: x.c_start):
            if iv.msg not in seen:
                seen.add(iv.msg)
                order.append(iv.msg)
    top = order[:10]
    gs = set(gold)
    dcg = sum(1.0 / math.log2(r + 2) for r, m in enumerate(top) if m in gs)
    idcg = sum(1.0 / math.log2(r + 2) for r in range(min(len(gold), 10)))
    out["nDCG@10"] = dcg / idcg
    out["ER@4k_ceiling"] = er_ceiling([lengths[g] for g in gold], 4000)
    return out


def er_ceiling(gold_lengths: list[int], budget: int) -> float:
    """Optimistic ER ceiling: the share of gold messages that fit if only the shortest ones were
    delivered, eligible content only (no role prefix, no separator)."""
    tot, k = 0, 0
    for L in sorted(gold_lengths):
        if tot + L > budget:
            break
        tot += L
        k += 1
    return k / len(gold_lengths)


# ------------------------------------------------------------------------------------------------------
# store-level map


def store_map(table: dict, file_texts: dict[str, str], chunks_by_file: dict[str, list[tuple[int, str]]],
              contents: dict[int, str]) -> dict[int, list[Interval]]:
    """chunk id -> intervals, for every persisted chunk of the store; validated."""
    m: dict[int, list[Interval]] = {}
    for f in table["files"]:
        rows = chunks_by_file.get(f["key"], [])
        ivs = origin_intervals(file_texts[f["key"]], f["layout"], [t for _, t in rows])
        for (cid, text), iv in zip(rows, ivs):
            validate_against_content(iv, text, contents)
            m[cid] = iv
    return m
