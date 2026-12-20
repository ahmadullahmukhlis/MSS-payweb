# Add bounded refund state reconciliation and refund capacity validation

- `validate_refunds`
- `refund_state_totals`
- `refund_state_counts`
- `refund_state_report`
- `require_balanced_refund_report`
- `refund_capacity`
- `require_refund_capacity`
- `refund_changes`
- `pending_refunds`
- `reconcile_settled_total`

Run `python -m pytest -q tests/test_refund_allocation_contracts_20261219.py`. CI pending.

Same captured payment and currency only. Reports are advisory; use a transaction or provider idempotency for actual refunds.
