# Refund balance reconciliation

Normalize provider refund records to a single payment and currency before calling refund_balance. Reports settled and reserved refunds, remaining refundable balance and over-allocation. This is a reconciliation calculation, not an atomic refund authorization or payment API.

Run `pytest tests/test_billing_refund_reconciliation.py`.
