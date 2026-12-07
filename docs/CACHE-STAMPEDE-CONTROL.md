# Lease-backed cache regeneration

Wrap Cache or DatabaseCache and Leases in CachedLoader. Cache misses acquire a bounded lease, recheck the cache, load, publish and release. Loader execution must finish before lease expiration; this is not a fencing mechanism.

Run `pytest tests/test_cache_stampede_control.py`.
