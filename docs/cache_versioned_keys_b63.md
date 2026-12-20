# Add version-scoped cache invalidation and validated key budgets

Existing hashes are preserved for valid components. Bulk invalidation validates all keys before writes, but backend failures are not atomic.

Ten regression cases.

Run `pytest tests/test_cache_versioned_keys.py tests/test_cache_versioned_keys_b63.py`.
