# Parse strong If-Match preconditions with strict malformed-header handling

Existing API enhancement; stricter validation may reject previously accepted inputs. Templates must be trusted application code.

```python
require_if_match(request.headers.get('if-match'),etag,allow_wildcard=False)
```

## Regression contracts
1. exact
2. list
3. comma tag
4. weak
5. missing
6. wildcard
7. wildcard disabled
8. malformed
9. trailing comma
10. bad current

Run `pytest tests/test_http_conditional_write_policy_b48.py`.
