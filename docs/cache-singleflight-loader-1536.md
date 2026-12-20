# cache-singleflight-loader

Coalesce overlapping synchronous loads per key in one process. Loaders must not recursively load the same key. This does not persist results or provide a distributed lock.

Import from `pyweb.cache_singleflight_loader`. Run `python -m pytest tests/test_cache_singleflight_loader_1536.py`.
