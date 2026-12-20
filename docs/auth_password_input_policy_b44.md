# Harden password intake with early length checks and explicit blocklist contracts

Existing module enhancement; review stricter input validation when upgrading.

```python
PasswordPolicy().validate(password,blocklist=is_compromised)
```

## Regression contracts
1. valid
2. whitespace preserved
3. unicode
4. byte limit
5. character limit
6. encoding
7. blocked
8. allowed
9. malformed blocklist
10. async blocklist

Run `python -m pytest tests/test_auth_password_input_policy.py tests/test_auth_password_input_policy_b44.py`.
