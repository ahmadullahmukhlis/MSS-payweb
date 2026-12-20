# Limit HTTP request buffering by bytes and chunk count with early length checks

Existing API enhancement; review stricter validation boundaries.

```python
RequestSizeLimit(app,max_bytes=1048576,max_chunks=1024)
```

## Regression contracts
1. exact
2. split
3. overflow
4. early reject
5. valid length
6. length mismatch
7. duplicate length
8. invalid length
9. chunk budget
10. disconnect

Run `pytest tests/test_http_request_size_limit.py tests/test_http_request_size_limit_b49.py`.
