# Add capped provider tax quote admission and per-line limits

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_tax_quote_ceiling import capped_tax_quote
# Configure the ceiling for your jurisdiction; not a tax-rate calculation.
# capped_tax_quote(provider,"USD",lines,jurisdiction="region",maximum_tax_bps=2000)
```

## Behavior contracts
1. within ceiling
2. currency
3. zero tax
4. above rate
5. zero net
6. total ceiling
7. net ceiling
8. negative provider tax
9. invalid rate
10. missing provider line

Run `python -m pytest tests/test_billing_tax_quote_ceiling.py`.
