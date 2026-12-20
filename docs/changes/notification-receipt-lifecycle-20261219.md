# Add authorized receipt transitions and delivery status reconciliation

- `validate_identity`
- `allowed_targets`
- `validate_transition`
- `receipt_snapshot`
- `transition_authorized`
- `require_transition`
- `receipt_batch`
- `receipt_counts`
- `receipt_report`
- `retry_receipt`

Test: `python -m pytest -q tests/test_notification_receipt_lifecycle_20261219.py`. CI pending.

Operator callbacks enforce receipt ownership. Retry only changes receipt state, not provider delivery.
