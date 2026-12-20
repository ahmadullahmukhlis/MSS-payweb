# Harden correlation middleware with explicit trust policy and configurable header

Existing API enhancement; review stricter validation when upgrading.

```python
CorrelationMiddleware(app,trust_incoming=True,header='X-Trace-ID')
```

## Regression contracts
1. generated
2. default untrusted
3. trusted
4. duplicate
5. malformed
6. case
7. replace response
8. custom
9. context restore
10. invalid policy

Run `pytest tests/test_http_correlation_context_b48.py`.
