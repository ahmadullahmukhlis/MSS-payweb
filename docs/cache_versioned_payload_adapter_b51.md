# Add explicit version migration reads and strict cache schema recognition

Existing API enhancement. Migration callbacks must be idempotent; concurrent cache writes are not compare-and-swap.

## Regression contracts
1. current
2. missing
3. null
4. stale
5. migrate
6. future
7. boolean
8. malformed
9. bad ttl
10. migration failure

Run `pytest tests/test_cache_versioned_payload_adapter.py tests/test_cache_versioned_payload_adapter_b51.py`.
