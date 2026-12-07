# Hybrid search

Search runs in three layers and fuses the results:

1. FTS5 BM25 — lexical match on any of the query's content words
2. Semantic — vector similarity over embeddings (sqlite-vec, 3072 dimensions)
3. RRF fusion — Reciprocal Rank Fusion with k=60 merges both rankings

This means a query matches both on exact keywords and on meaning. Lexical
catches names and identifiers; semantic catches paraphrase. RRF gives you the
best of both without hand-tuned weights. --no-hybrid turns the semantic leg off and searches keywords only.
