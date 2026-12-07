# Reflect: synthesis over memory and the knowledge graph

reflect does deeper synthesis over the memory plus the knowledge graph. Instead
of returning raw chunks, it reasons across them, asks the model to cite, and
lists the candidate sources. answer is the command that checks its citations
against the retrieved chunks. reflect is slower than search (a few seconds)
because it composes; use it when a question needs connecting dots across
several memories.
