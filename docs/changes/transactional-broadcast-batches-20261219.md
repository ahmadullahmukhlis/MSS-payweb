# Add transactional broadcast batch preparation and publication

- `validate_limits`
- `prepare_publication`
- `prepare_batch`
- `batch_summary`
- `require_transaction`
- `publish_checked`
- `publish_batch`
- `publish_authorized`
- `batch_report`
- `publish_report`

Test: `python -m pytest -q tests/test_transactional_broadcast_batches_20261219.py`. CI pending.

Caller owns transaction and rollback; returned IDs do not indicate commit or subscriber delivery.
