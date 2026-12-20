# Add configured price catalog expectation checks before checkout

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_provider_price_expectations import checked_price, PriceExpectation
# checked_price(catalog,"basic",{"basic":PriceExpectation("usd",100,"month")})
```

## Behavior contracts
1. matching
2. currency mismatch
3. amount mismatch
4. interval mismatch
5. plan mismatch
6. one time
7. unknown plan no call
8. invalid amount
9. invalid interval
10. boolean amount

Run `python -m pytest tests/test_billing_provider_price_expectations.py`.
