# Validate trusted host patterns and bounded normalized host configuration

Existing API enhancement; review stricter validation boundaries.

```python
install_host_guard(app,['example.test','*.example.test'])
```

## Regression contracts
1. exact
2. deny
3. wildcard
4. wildcard apex
5. normalize
6. wildcard all
7. wildcard middle
8. empty label
9. host port
10. infinite inventory

Run `pytest tests/test_http_trusted_host_guard.py tests/test_http_trusted_host_guard_b49.py`.
