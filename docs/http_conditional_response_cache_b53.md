# Add bounded JSON conditional responses with explicit HEAD validation

Existing API enhancement. 

## Regression contracts
1. canonical
2. weak
3. strong
4. comma tag
5. wildcard
6. head
7. invalid header
8. trailing comma
9. limit
10. head type

Run `pytest tests/test_http_conditional_response_cache.py tests/test_http_conditional_response_cache_b53.py`.
