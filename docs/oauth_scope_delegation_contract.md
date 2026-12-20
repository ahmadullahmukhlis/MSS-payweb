# Add explicit scope downscoping for delegated operations

Opt-in API; existing defaults unchanged. Use server-defined policy configuration.

```python
from pyweb.oauth_scope_policy import ScopePolicy
from pyweb.oauth_scope_delegation_contract import delegate_scopes
delegate_scopes(ScopePolicy(["read","write"]),["read","write"],["read"],ceiling=["read"])
```

## Behavior contracts
1. downscope
2. stable order
3. parent escalation
4. ceiling denial
5. required scope
6. required pass
7. empty denied
8. unknown scope
9. explicit parent
10. duplicate canonical

Run `python -m pytest tests/test_oauth_scope_delegation_contract.py`.
