# Add conditional deployment environment contracts with value-free diagnostics

Opt-in API; existing defaults unchanged.

```python
from pyweb.deployment_conditional_environment import verify_profile
verify_profile(environ,'prod',{'prod':['DATABASE_URL']},common=['APP_KEY'])
```

## Behavior contracts
1. selected
2. local
3. missing
4. common
5. overlap
6. unknown
7. blank
8. invalid field
9. duplicate
10. secret not reported

Run `python -m pytest tests/test_deployment_conditional_environment.py`.
