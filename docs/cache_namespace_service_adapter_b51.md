# Add scoped namespace derivation and validate namespaced cache writes

Existing API enhancement.

## Regression contracts
1. roundtrip
2. default
3. namespace isolation
4. child isolation
5. stable child
6. parent isolation
7. forget
8. invalid child
9. invalid key
10. invalid ttl

Run `pytest tests/test_cache_namespace_service_adapter.py tests/test_cache_namespace_service_adapter_b51.py`.
