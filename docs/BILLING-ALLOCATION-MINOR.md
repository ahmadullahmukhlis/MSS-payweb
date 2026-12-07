# Exact minor-unit allocation for billing

Allocate integer minor-unit amounts across invoice items or settlement beneficiaries with largest-remainder rounding and stable key tie-breaking. Supports signed adjustments and zero weights. This is calculation only, not a payment execution or ledger posting service.

Run `pytest tests/test_billing_allocation_minor.py`.
