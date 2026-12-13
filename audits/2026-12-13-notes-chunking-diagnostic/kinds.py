"""Kind of a chunk, from the directory part of source_file, `section` and (for files directly in a memory
directory) `chunk_type`. Fixed 2026-12-13 after listing the directory vocabulary of the snapshot and before computing
any length or item count. First matching rule wins.

  entity-compiled / entity-frontmatter / entity-timeline   section is that value (entity files, memory/entities/)
  personal-doc     under memory/mac-docs/                 (owner's personal documents synced from the Mac)
  ocr-cache        under tools/nox-mem/cache/             (OCR text of documents)
  import           under shared/imports/                  (static imports of repositories)
  session          under sessions/                        (distilled agent session transcripts)
  event-log        under events/                          (event logs from the Mac and the hosts)
  daily-note       file directly in memory/ or agents/<a>/memory/ whose name starts with YYYY-MM-DD
  lesson           chunk_type 'lesson', or under shared/lessons/ or memory/lessons/
  decision         chunk_type 'decision', or under shared/decisions/ or memory/decisions/
  typed-memory     any other file directly in memory/ or agents/<a>/memory/ or under memory/feedback/
                   (project, pending, person, feedback, other typed memory files)
  report-digest    under memory/reports|digests|dreaming|archive|_archive|.dreams/
  graph-node       chunk_type 'graph_node'
  doc              under docs/
  shared-other     any other path under shared/, or a root-level file of chunk_type 'shared'
  other            everything else
"""
import re

KIND_ORDER = ["daily-note", "event-log", "session", "lesson", "decision", "typed-memory", "report-digest",
              "entity-compiled", "entity-frontmatter", "entity-timeline", "import", "personal-doc", "ocr-cache",
              "doc", "shared-other", "graph-node", "other"]

MEMDIR = re.compile(r"^(?:memory|agents/[^/]+/memory)$")
DATED = re.compile(r"^\d{4}-\d{2}-\d{2}")
REPORT = re.compile(r"^memory/(?:reports|digests|dreaming|archive|_archive|\.dreams)(?:/|$)")


def kind_of(source_file, section, chunk_type):
    parts = (source_file or "").split("/")
    d, base = "/".join(parts[:-1]), parts[-1]
    if section in ("compiled", "frontmatter", "timeline"):
        return f"entity-{section}"
    if d == "memory/mac-docs" or d.startswith("memory/mac-docs/"):
        return "personal-doc"
    if d == "tools/nox-mem/cache" or d.startswith("tools/nox-mem/cache/"):
        return "ocr-cache"
    if d == "shared/imports" or d.startswith("shared/imports/"):
        return "import"
    if d == "sessions" or d.startswith("sessions/"):
        return "session"
    if d == "events" or d.startswith("events/"):
        return "event-log"
    if MEMDIR.match(d) and DATED.match(base):
        return "daily-note"
    if chunk_type == "lesson" or d in ("shared/lessons", "memory/lessons") or d.startswith("shared/lessons/"):
        return "lesson"
    if chunk_type == "decision" or d in ("shared/decisions", "memory/decisions") or d.startswith("shared/decisions/"):
        return "decision"
    if MEMDIR.match(d) or d == "memory/feedback":
        return "typed-memory"
    if REPORT.match(d + "/"):
        return "report-digest"
    if chunk_type == "graph_node":
        return "graph-node"
    if d == "docs" or d.startswith("docs/"):
        return "doc"
    if d == "shared" or d.startswith("shared/") or (d == "" and chunk_type == "shared"):
        return "shared-other"
    return "other"


if __name__ == "__main__":
    assert kind_of("memory/2026-04-05.md", None, "daily") == "daily-note"
    assert kind_of("agents/nox/memory/2026-04-05-x.md", None, "daily") == "daily-note"
    assert kind_of("memory/lessons.md", None, "lesson") == "lesson"
    assert kind_of("memory/projects.md", None, "project") == "typed-memory"
    assert kind_of("memory/entities/decisions/x.md", "compiled", "other") == "entity-compiled"
    assert kind_of("memory/reports/x.md", None, "other") == "report-digest"
    assert kind_of("events/mac/repo/x.jsonl", None, "daily") == "event-log"
    assert kind_of("x.md", None, "graph_node") == "graph-node"
    print("kinds selftest ok")
