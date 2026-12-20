# Add bounded named URL parameters and explicit cache admission controls

Existing API enhancement; stricter inputs may reject legacy configuration.

## Regression contracts
1. path
2. hit
3. bypass
4. capacity
5. invalidate
6. new route
7. boolean
8. long value
9. bad policy
10. bad mapping

Run `pytest tests/test_routing_named_url_cache.py tests/test_routing_named_url_cache_b52.py`.
