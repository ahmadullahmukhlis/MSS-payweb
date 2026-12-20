# Add explicit dual-stack CIDR admission with deny precedence

Opt-in API; existing defaults unchanged.

```python
from pyweb.network_cidr_admission_policy import NetworkAdmission
NetworkAdmission(allow=["10.0.0.0/8"], deny=["10.1.0.0/16"]).permits("10.2.0.1")
```

## Behavior contracts
1. ipv4 allow
2. deny priority
3. default deny
4. ipv6 allow
5. invalid literal
6. mapped default
7. mapped opt in
8. scoped rejected
9. network budget
10. duplicate rule

Run `python -m pytest tests/test_network_cidr_admission_policy.py`.
