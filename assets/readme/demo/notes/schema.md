# Storage schema

Everything lives in a single SQLite file, with no external database or vector
service.

- chunks + chunks_fts: the memories and their FTS5 full-text index
- vec_chunks: vector embeddings (sqlite-vec, 3072 dimensions)
- kg_entities + kg_relations: the knowledge graph extracted from chunks
- typed retention: each chunk type has a recency half-life (lessons 180 days,
  daily notes 90, feedback none). Nothing is deleted by age.

One file you can back up, copy, or inspect with any SQLite tool.
