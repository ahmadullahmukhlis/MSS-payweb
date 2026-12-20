# Add transaction-bound broadcast validation and batch publishing

Ten operations:
- `validate_channel`
- `encode_payload`
- `prepare_broadcast`
- `prepare_encoded_batch`
- `require_transaction`
- `publish_encoded_checked`
- `publish_encoded_batch`
- `encoded_batch_summary`
- `publish_encoded_authorized`
- `publish_encoded_report`

Run `python -m pytest -q tests/test_transaction_broadcast_contracts_20261217.py`. CI pending.

Callers own commit/rollback and authorization on non-authorized variants. Batch validation precedes insertion; database exceptions require rollback.
