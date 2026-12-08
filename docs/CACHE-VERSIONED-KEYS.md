# Versioned cache namespace adapter

Wrap an existing Cache or DatabaseCache with a deployment/schema version to isolate incompatible cached values. Older versions expire using their original TTL; no global deletion occurs.

Run `pytest tests/test_cache_versioned_keys.py`.
