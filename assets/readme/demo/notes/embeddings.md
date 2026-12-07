# Embeddings and providers

By default nox-mem embeds with Google Gemini (3072 dimensions). The provider is
set by configuration: NOX_EMBEDDING_PROVIDER=openai with NOX_EMBEDDING_BASE_URL
points it at an OpenAI-compatible endpoint, including a local server. Switching
provider means re-embedding the store, because old and new vectors do not share
a space. reflect can use an OpenAI-compatible LLM too (NOX_LLM_PROVIDER=openai,
NOX_LLM_BASE_URL, NOX_LLM_MODEL); answer uses Gemini. Without any embedding
key, search still works on keywords alone (FTS5).
