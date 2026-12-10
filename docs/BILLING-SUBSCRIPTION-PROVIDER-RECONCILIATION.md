# Owned provider subscription reconciliation

Read-only reconciliation of a local subscription projection with Stripe. Both local and provider customer identifiers must match. It reports discrepancies without rewriting webhook ordering metadata. Use operator authorization and bounded request rates.

Run `pytest tests/test_billing_subscription_provider_reconciliation.py`.
