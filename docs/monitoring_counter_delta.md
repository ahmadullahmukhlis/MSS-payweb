# Add reset-aware labeled metric counter snapshot differences

Opt-in API; existing defaults unchanged.

```python
from pyweb.monitoring_counter_delta import counter_delta
counter_delta(previous_snapshot,current_snapshot)
```

## Behavior contracts
1. increment
2. unchanged
3. multiple
4. reset rejected
5. reset current
6. label mismatch
7. negative
8. boolean
9. limit
10. empty

Run `python -m pytest tests/test_monitoring_counter_delta.py`.
