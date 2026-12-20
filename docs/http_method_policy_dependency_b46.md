# Extend explicit HTTP method policies with optional HEAD support

Existing module enhancement; review stricter validation boundaries.

```python
require_methods('GET',head_with_get=True)
```

## Regression contracts
1. allowed
2. denied
3. sorted allow
4. head opt in
5. head default
6. head without get
7. explicit head
8. invalid method
9. empty
10. invalid flag

Run `python -m pytest tests/test_http_method_policy_dependency.py tests/test_http_method_policy_dependency_b46.py`.
