# Generation-based cache tag invalidation

Use a dedicated cache namespace. Tag invalidation rotates generations rather than scanning keys. Concurrent first access can cause extra misses; this is not an atomic distributed consistency mechanism. Old entries expire naturally.

Run `pytest tests/test_cache_tag_generation.py`.
