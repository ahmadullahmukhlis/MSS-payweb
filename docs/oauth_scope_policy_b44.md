# Bound OAuth scope parsing and reject malformed consent inventories

Existing module enhancement; review stricter input validation when upgrading.

```python
ScopePolicy(['read','write'],defaults=['read']).consent('read write','read')
```

## Regression contracts
1. default
2. deduplication
3. explicit empty
4. canonical consent
5. escalation
6. unconfigured granted
7. text budget
8. control space
9. mapping rejected
10. iterator budget

Run `python -m pytest tests/test_oauth_scope_policy.py tests/test_oauth_scope_policy_b44.py`.
