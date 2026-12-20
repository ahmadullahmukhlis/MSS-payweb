# Add read-only refund request admission against captured and reserved balances

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_refund_request_budget import refund_plan
refund_plan(1000, [], 250)
# Recheck and reserve in a transaction before any actual refund.
```

## Behavior contracts
1. empty history
2. settled
3. pending reserved
4. failed not reserved
5. cancelled not reserved
6. insufficient
7. overallocated
8. minimum
9. duplicate refunds
10. history limit

Run `python -m pytest tests/test_billing_refund_request_budget.py`.
