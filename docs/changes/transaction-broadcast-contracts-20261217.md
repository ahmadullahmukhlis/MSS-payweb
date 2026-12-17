# Add transaction-bound broadcast validation and batch publishing

Ten operations:
- `validate_channel`
- `encode_payload`
- `prepare_broadcast`
- `prepare_batch`
- `require_transaction`
- `publish_checked`
- `publish_batch`
- `batch_summary`
- `publish_authorized`
- `publish_report`

Run `python -m pytest -q tests/test_transaction_broadcast_contracts_20261217.py`. CI pending.

Callers own commit/rollback and authorization on non-authorized variants. Batch validation precedes insertion; database exceptions require rollback.
