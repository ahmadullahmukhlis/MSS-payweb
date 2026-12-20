# Add atomic allowlisted nested-data patch operations

Opt-in API; existing defaults unchanged.

```python
from pyweb.nested_atomic_patch_contract import apply_patch
apply_patch({"profile":{"name":"A"}}, [{"op":"set","path":"profile.name","value":"B"}], allowed=["profile.name"])
```

## Behavior contracts
1. set nested
2. new leaf
3. remove
4. ordered test
5. test mismatch
6. missing remove
7. path allowlist
8. extra field
9. operation budget
10. atomic failure

Run `python -m pytest tests/test_nested_atomic_patch_contract.py`.
