# Cache bulk read-through adapter

Wrap Cache or DatabaseCache to batch-load missing keys, including cached null values. Loader must return exactly the requested keys. Writes are per-key rather than atomic; concurrent misses may cause duplicate loading.

Run `pytest tests/test_cache_bulk_read_through.py`.
