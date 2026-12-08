# Model-scoped AI embedding cache

Wrap an existing embedding provider. Use a namespace that identifies the exact model revision, tenant and privacy scope. Cached vectors can contain sensitive information and must be protected. Cache misses are not synchronized across workers; rotate namespaces when changing embedding models.

Run `pytest tests/test_ai_embedding_cache_adapter.py`.
