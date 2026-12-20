# Strengthen cookie configuration and add consistent scoped deletion

Existing module enhancement; review stricter input validation when upgrading. Notification templates must be trusted application code.

```python
CookiePolicy('sid',path='/app').delete(response)
```

## Regression contracts
1. secure defaults
2. host prefix
3. secure prefix
4. domain labels
5. domain valid
6. path controls
7. invalid name type
8. value controls
9. age bound
10. scoped delete

Run `python -m pytest tests/test_security_cookie_policy_contract.py tests/test_security_cookie_policy_contract_b44.py`.
