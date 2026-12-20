# Add bounded refund balance and settlement reconciliation

Ten operations:
- `bounded_refund_balance`
- `validate_balance`
- `reserved_minor`
- `overallocated_minor`
- `can_refund`
- `require_refundable`
- `settlement_ratio`
- `balance_changes`
- `refund_report`
- `require_balanced_refunds`

Run `python -m pytest -q tests/test_refund_balance_contracts_20261217.py`. CI pending.
Balance checks are advisory snapshots, not atomic refund authorization or provider confirmation.
