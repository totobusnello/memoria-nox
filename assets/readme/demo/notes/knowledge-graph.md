# Knowledge graph

kg-extract uses Gemini to extract entities (people, projects, systems) and the
relations between them from your memories; ingest alone does not build the
graph. You can then query an entity (kg-query), walk the graph between two
entities (kg-path), or build a merged cross-source view. The graph is stored in
the same SQLite file as the chunks.
