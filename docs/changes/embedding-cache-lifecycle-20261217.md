# Add embedding cache key inspection and bounded batch workflows

Ten operations:
- `key_for`
- `cached_vector`
- `has_embedding`
- `store_embedding`
- `refresh_embedding`
- `forget_embedding`
- `embed_many`
- `cached_many`
- `forget_many`
- `with_namespace`

Run `python -m pytest -q tests/test_embedding_cache_lifecycle_20261217.py`. CI pending.
