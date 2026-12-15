# Storage schema

Everything lives in a single SQLite file, with no external database or vector
service.

- chunks + chunks_fts: the memories and their FTS5 full-text index
- vec_chunks: vector embeddings (sqlite-vec, 3072 dimensions)
- kg_entities + kg_relations: the knowledge graph, built by kg-extract
- typed retention: each chunk type has a recency half-life (lessons 180 days,
  decisions and projects 365, daily notes 90, feedback none). Nothing is
  deleted by age.

Back it up with sqlite3's .backup command; the store runs in WAL mode, so a
plain file copy is safe only when nothing is writing.
