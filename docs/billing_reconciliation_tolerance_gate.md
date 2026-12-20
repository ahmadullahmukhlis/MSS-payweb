# Add currency-specific reconciliation tolerance reports without netting exceptions

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_reconciliation_tolerance_gate import reconciliation_gate
reconciliation_gate([],[],tolerances={"USD":0})
```

## Behavior contracts
1. exact match
2. within tolerance
3. above tolerance
4. missing entry
5. unexpected entry
6. currency mismatch
7. offsets not netted
8. unknown currency
9. duplicate reference
10. inventory bound

Run `python -m pytest tests/test_billing_reconciliation_tolerance_gate.py`.
