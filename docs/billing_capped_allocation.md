# Add capped proportional minor-unit allocation for financial balances

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_capped_allocation import allocate_capped
allocate_capped(100, {"a":1,"b":1}, {"a":20,"b":100})
```

## Behavior contracts
1. proportional
2. cap redistribution
3. multiple caps
4. zero weight
5. zero total
6. rounding tie
7. capacity shortfall
8. zero weight capacity
9. mismatched keys
10. boolean rejected

Run `python -m pytest tests/test_billing_capped_allocation.py`.
