# Add reconciled customer balance statement continuity checks

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_balance_statement_contract import balance_statement
balance_statement(0,[],currency="USD")
```

## Behavior contracts
1. opening only
2. debit
3. credit
4. continuity
5. opening applied
6. invalid ending
7. wrong currency
8. duplicate id
9. sequence order
10. inventory bound

Run `python -m pytest tests/test_billing_balance_statement_contract.py`.
