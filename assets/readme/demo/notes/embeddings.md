# Embeddings and providers

By default nox-mem embeds with Google Gemini (3072 dimensions). The provider is
swappable: NOX_EMBEDDING_PROVIDER=openai with NOX_EMBEDDING_BASE_URL points it
at any OpenAI-compatible endpoint, including a local server. The LLM used by
reflect is configured the same way (NOX_LLM_BASE_URL, NOX_LLM_MODEL); answer
uses Gemini. Without
any embedding key, search still works on keywords alone (FTS5).
