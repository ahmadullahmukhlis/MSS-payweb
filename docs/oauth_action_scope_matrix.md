# Add explicit action-to-OAuth-scope authorization matrix

Opt-in API; existing defaults unchanged.

```python
from pyweb.oauth_scope_policy import ScopePolicy
from pyweb.oauth_action_scope_matrix import ActionScopes
matrix=ActionScopes(ScopePolicy(["read","write"]),{"edit":["read","write"]})
matrix.require("edit",["read","write"])
```

## Behavior contracts
1. single scope
2. all required
3. missing scope
4. unknown action
5. unknown scope
6. empty scope
7. space delimited
8. require denial
9. require success
10. empty rule rejected

Run `python -m pytest tests/test_oauth_action_scope_matrix.py`.
