# cache-key-tags-index

Process-local thread-safe tag membership index. Invalidation returns keys for the caller to delete; it does not delete backend cache entries.

Import from `pyweb.cache_key_tags_index`. Run `python -m pytest tests/test_cache_key_tags_index_1532.py`.
