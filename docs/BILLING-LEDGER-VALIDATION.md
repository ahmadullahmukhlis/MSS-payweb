# Payment reconciliation comparison

Reconcile normalized payment records from the billing service and settlement exports using stable references, integer minor units and ISO-style currency codes. Reports matched references, missing or mismatched records and currency-specific differences. No automatic financial adjustments are performed.

Run `pytest tests/test_billing_ledger_validation.py`.
