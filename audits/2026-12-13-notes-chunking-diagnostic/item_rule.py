"""Item-counting rule for the notes-chunking diagnostic (fixed 2026-12-13 before any count was computed).

An "item start" is a line of the chunk that matches ONE of the patterns below; each line counts at most once.

  heading      ^ {0,3}#{1,6}\\s+\\S
  list item    ^ ?([-*+•]|\\d{1,3}[.)])\\s+\\S      top level only: indentation of 0 or 1 space
  dated line   a line that begins (after an optional bullet, '**', '[' or '(') with a date
               YYYY-MM-DD, D/M or D/M/YY(YY), or a clock time H:MM / HH:MM
  table row    a line starting with '|' that is not a separator row (|---|) and is not a header row
               (a row immediately followed by a separator row)
  speaker turn ^\\s*(\\*\\*)?(user|assistant|human|system)(\\*\\*)?\\s*:   (case-insensitive)

items(chunk) = max(1, number of item-start lines). A chunk with no marker is one prose item.
multi-item   = items >= 3.

Sensitivities (reported, not primary):
  all_markers  same patterns, but list items at ANY indentation (nested bullets count)
  paragraphs   number of non-empty blocks separated by one or more blank lines
"""
import re

HEADING = re.compile(r"^ {0,3}#{1,6}\s+\S")
LIST_TOP = re.compile(r"^ ?(?:[-*+•]|\d{1,3}[.)])\s+\S")
LIST_ANY = re.compile(r"^\s*(?:[-*+•]|\d{1,3}[.)])\s+\S")
DATED = re.compile(
    r"^\s*(?:(?:[-*+•]|\d{1,3}[.)])\s+)?(?:\*\*|\[|\()?\s*"
    r"(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?(?!\d)|\d{1,2}:\d{2}(?!\d))"
)
TABLE = re.compile(r"^\s*\|")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
SPEAKER = re.compile(r"^\s*(?:\*\*)?(?:user|assistant|human|system)(?:\*\*)?\s*:", re.I)
BLANK_SPLIT = re.compile(r"\n\s*\n")


def _item_lines(lines, list_re):
    n = 0
    for i, ln in enumerate(lines):
        if HEADING.match(ln) or list_re.match(ln) or DATED.match(ln) or SPEAKER.match(ln):
            n += 1
            continue
        if TABLE.match(ln) and not TABLE_SEP.match(ln):
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not TABLE_SEP.match(nxt):  # header rows are followed by the separator
                n += 1
    return n


def count_items(text):
    """Return (items_primary, items_all_markers, paragraphs) for one chunk text."""
    text = text or ""
    lines = text.split("\n")
    prim = max(1, _item_lines(lines, LIST_TOP))
    allm = max(1, _item_lines(lines, LIST_ANY))
    paras = max(1, len([b for b in BLANK_SPLIT.split(text) if b.strip()]))
    return prim, allm, paras


def _selftest():
    assert count_items("just prose, one item.") == (1, 1, 1)
    t = "# h\n- a\n- b\n  - nested\n\npara"
    p, a, g = count_items(t)
    assert (p, a, g) == (3, 4, 2), (p, a, g)
    t = "| col | col2 |\n|---|---|\n| x | y |\n| z | w |"
    assert count_items(t)[0] == 2, count_items(t)
    t = "2026-04-05: did x\n**2026-04-06** did y\n- 10:30 call\nfree text"
    assert count_items(t)[0] == 3, count_items(t)
    t = "User: hi\nAssistant: hello\nuser: again"
    assert count_items(t)[0] == 3
    # a version number or an IP-like token must not count as a dated line
    assert count_items("1.2.3 released\n192.168.0.1 host")[0] == 1, count_items("1.2.3 released\n192.168.0.1 host")
    print("item_rule selftest ok")


if __name__ == "__main__":
    _selftest()
