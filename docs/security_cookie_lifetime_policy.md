# Add bounded browser cookie issuance and deletion lifetime policy

Opt-in API; existing defaults unchanged.

```python
from pyweb.security_cookie_policy_contract import CookiePolicy
from pyweb.security_cookie_lifetime_policy import CookieLifetime
cookies=CookieLifetime(CookiePolicy("__Host-session"),maximum_age=3600)
# cookies.issue(response, token, age=1800); cookies.clear(response)
```

## Behavior contracts
1. issue age
2. secure
3. httponly
4. scope
5. clear scope
6. clear age
7. maximum
8. zero age
9. newline
10. boolean age

Run `python -m pytest tests/test_security_cookie_lifetime_policy.py`.
