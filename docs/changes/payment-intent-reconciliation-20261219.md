# Add secret-free payment intent reconciliation and fulfillment checks

- `validate_expected_payment`
- `payment_snapshot`
- `payment_phase`
- `payment_differences`
- `payment_reconciliation`
- `require_reconciled_payment`
- `retrieve_reconciled_payment`
- `validate_payment_selection`
- `reconcile_payments`
- `payment_batch_report`

Test: `python -m pytest -q tests/test_payment_intent_reconciliation_20261219.py`. CI pending.

Read-only reconciliation does not perform fulfillment, verify webhook authenticity, or replace server-side order ownership and deduplication. No client secret is returned.
