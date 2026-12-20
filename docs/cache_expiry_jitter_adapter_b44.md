# Validate cache jitter callbacks and preserve positive expiration bounds

Existing module enhancement; review stricter input validation when upgrading. Notification templates must be trusted application code.

```python
JitteredCache(cache,spread=10).put('key',value,ttl=60)
```

## Regression contracts
1. max jitter
2. short ttl
3. zero spread
4. one second
5. negative rng
6. invalid rng no write
7. boolean rng
8. ttl cap
9. get default
10. forget forwarded

Run `python -m pytest tests/test_cache_expiry_jitter_adapter.py tests/test_cache_expiry_jitter_adapter_b44.py`.
