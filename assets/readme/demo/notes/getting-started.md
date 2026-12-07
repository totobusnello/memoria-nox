# Getting started

Install globally: npm install -g nox-mem
The store is one SQLite file, ~/.nox-mem/nox.db by default (override with NOX_DB_PATH).
Run nox-mem stats: the schema initializes itself on first run.
Then ingest markdown files, vectorize, and search or answer.
The same memory is also served over HTTP (nox-mem-api) and MCP (nox-mem-mcp,
22 tools), so agents like Claude Code or Cursor can use it.
