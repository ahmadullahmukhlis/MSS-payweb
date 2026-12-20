# Preserve multi-line HTTP Vary fields and normalize cache variation safely

Existing module enhancement; review stricter validation boundaries.

```python
vary(response,'Accept-Encoding','Origin')
```

## Regression contracts
1. new
2. case
3. multiple lines
4. wildcard
5. wildcard multiple
6. dedup existing
7. empty
8. invalid new
9. invalid existing
10. budget

Run `python -m pytest tests/test_http_response_vary_policy.py tests/test_http_response_vary_policy_b46.py`.
