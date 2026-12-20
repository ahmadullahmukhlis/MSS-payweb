# Prevent ambiguous JSON keys and add explicit query-aware request fingerprints

Existing API enhancement. 

```python
fingerprint('POST','/orders',body,principal=user_id,query='mode=fast')
```

## Regression contracts
1. canonical
2. principal
3. query
4. empty query
5. invalid keys
6. nan
7. tuple
8. depth
9. control query
10. control principal

Run `pytest tests/test_http_idempotency_fingerprint.py tests/test_http_idempotency_fingerprint_b50.py`.
