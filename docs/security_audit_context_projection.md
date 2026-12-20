# Add bounded scalar audit context with sensitive-field suppression

Opt-in API; existing defaults unchanged. Use server-defined policy configuration.

```python
from pyweb.security_audit_context_projection import audit_context
audit_context({"user_id":1,"token":"sensitive"},["user_id","token"])
```

## Behavior contracts
1. allowlist
2. missing field
3. secret redacted
4. case insensitive
5. null preserved
6. nested rejected
7. nonfinite
8. control rejected
9. byte budget
10. duplicate fields

Run `python -m pytest tests/test_security_audit_context_projection.py`.
