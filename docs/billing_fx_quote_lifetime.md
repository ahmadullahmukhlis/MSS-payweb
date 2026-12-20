# Add time-bound currency conversion quotes with explicit currency pair checks

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_fx_quote_lifetime import FXQuote, convert_quote
# Quote must come from a trusted provider, not the client.
# convert_quote(quote,100,source="USD",target="AFN",now=epoch_seconds)
```

## Behavior contracts
1. conversion
2. issued boundary
3. expired boundary
4. future issued
5. pair mismatch
6. lifetime cap
7. negative amount
8. different precision
9. invalid rate
10. boolean timestamp

Run `python -m pytest tests/test_billing_fx_quote_lifetime.py`.
