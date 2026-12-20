# Add password confirmation pair admission with existing password policy

Opt-in API; existing defaults unchanged.

```python
from pyweb.auth_password_confirmation_pair import confirm_password
# Pass form inputs and your existing blocklist before hashing.
# confirm_password(password, confirmation, blocklist=blocked)
```

## Behavior contracts
1. matching
2. mismatch
3. minimum length
4. custom policy
5. blocklisted
6. blocklist pass
7. unicode preserved
8. no normalization
9. byte limit
10. wrong type

Run `python -m pytest tests/test_auth_password_confirmation_pair.py`.
