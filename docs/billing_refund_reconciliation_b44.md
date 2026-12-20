# Harden refund reconciliation with bounded ledger admission and exact excess reporting

Existing module enhancement; review stricter input validation when upgrading.

```python
refund_balance(1000,refund_records,maximum=1000)
```

## Regression contracts
1. settled
2. pending
3. failed
4. cancelled
5. overallocated
6. duplicate
7. missing fields
8. invalid state type
9. amount cap
10. inventory cap

Run `python -m pytest tests/test_billing_refund_reconciliation.py tests/test_billing_refund_reconciliation_b44.py`.
