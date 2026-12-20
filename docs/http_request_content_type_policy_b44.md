# Validate HTTP media type tokens and reject ambiguous duplicate content types

Existing module enhancement; review stricter input validation when upgrading. Notification templates must be trusted application code.

```python
# Depends(require_media_types('application/json'))
```

## Regression contracts
1. json
2. case normalization
3. parameters
4. vendor type
5. missing
6. duplicates
7. comma combined
8. unsupported
9. wildcard policy
10. control header

Run `python -m pytest tests/test_http_request_content_type_policy.py tests/test_http_request_content_type_policy_b44.py`.
