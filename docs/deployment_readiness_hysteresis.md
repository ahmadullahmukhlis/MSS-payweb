# Add thread-safe consecutive probe readiness transition policy

Opt-in API; existing defaults unchanged.

```python
from pyweb.deployment_readiness_hysteresis import ReadinessHysteresis
gate=ReadinessHysteresis(successes=2,failures=3)
gate.observe({'ready':True})
```

## Behavior contracts
1. initial
2. success threshold
3. failure threshold
4. reset success
5. reset failure
6. saturating
7. no transition
8. immediate
9. invalid policy
10. invalid report

Run `python -m pytest tests/test_deployment_readiness_hysteresis.py`.
