# Add exact usage-based completion cost estimates with explicit pricing tables

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_completion_cost_estimate import TokenPrice, estimate_cost
# Prices are caller-supplied, in a single chosen currency per million tokens.
# estimate_cost(usage,{"model":TokenPrice("2","4")})
```

## Behavior contracts
1. input cost
2. output cost
3. total cost
4. zero usage
5. free price
6. unknown model
7. negative usage
8. inconsistent usage
9. invalid price
10. negative price

Run `python -m pytest tests/test_ai_completion_cost_estimate.py`.
