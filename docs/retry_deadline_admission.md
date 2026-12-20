# Add deadline-aware retry scheduling with server delay policy

Opt-in API; existing defaults unchanged.

```python
from pyweb.retry_deadline_admission import retry_decision
retry_decision(attempt=1, maximum_attempts=3, elapsed=0, budget=10, base=1, cap=5, status=503, idempotent=True)
```

## Behavior contracts
1. first delay
2. exponential
3. non idempotent
4. nonretryable
5. attempt limit
6. server delay
7. server cap
8. deadline
9. execution reserve
10. invalid timing

Run `python -m pytest tests/test_retry_deadline_admission.py`.
