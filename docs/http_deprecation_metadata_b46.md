# Add safe deprecation documentation links and exact UTC date semantics

Existing module enhancement; review stricter validation boundaries.

```python
deprecation_headers(deprecated_at=start,documentation_url='https://example.test/upgrade')
```

## Regression contracts
1. epoch
2. sunset
3. naive
4. earlier
5. timezone
6. negative fraction
7. documentation
8. insecure url
9. credentials
10. header injection

Run `python -m pytest tests/test_http_deprecation_metadata.py tests/test_http_deprecation_metadata_b46.py`.
