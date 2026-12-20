# Enforce explicit no-store response policies and remove stale cache validators

Existing API enhancement.

```python
apply_no_store(response)
```

## Regression contracts
1. cache control
2. pragma
3. expires
4. overwrite
5. etag
6. last modified
7. retain
8. surrogate
9. unrelated
10. invalid policy

Run `pytest tests/test_http_no_store_dependency.py tests/test_http_no_store_dependency_b50.py`.
