# Bound tag inventories and add bulk tag invalidation

Generic backends do not provide atomic tag generation or multi-tag invalidation. Use AtomicCache for Redis atomicity.

Ten regression cases.

Run `pytest tests/test_cache_tag_generation.py tests/test_cache_tag_generation_b63.py`.
