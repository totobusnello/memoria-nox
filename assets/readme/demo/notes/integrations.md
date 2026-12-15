# Agent integrations

nox-mem speaks MCP. Run nox-mem-mcp and any MCP-capable agent gets 22 tools:
search, answer, reflect, knowledge-graph queries, decisions, cross-source
search, and more. The HTTP API (nox-mem-api, port 18802, NOX_API_PORT to
change it) exposes /api/search, /api/answer, /api/reflect, /api/kg and
/api/health for clients without MCP. One memory file, three ways in: CLI,
HTTP and MCP.
