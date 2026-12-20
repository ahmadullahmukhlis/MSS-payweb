# Add explicit negative cache admission and refresh controls

Existing API enhancement. 

## Regression contracts
1. hit
2. negative
3. hit ttl
4. miss ttl
5. refresh
6. uncached miss
7. bypass negative
8. invalidate
9. invalid policy
10. invalid ttl

Run `pytest tests/test_cache_explicit_negative_lookup.py tests/test_cache_explicit_negative_lookup_b51.py`.
