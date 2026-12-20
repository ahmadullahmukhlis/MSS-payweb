# Add bounded mail preparation and transactional delivery batches

Ten operations:
- `validate_header`
- `prepare`
- `payload_size`
- `prepare_batch`
- `send_checked`
- `send_transactional`
- `send_batch`
- `batch_summary`
- `deliver_checked`
- `send_batch_report`

Run `python -m pytest -q tests/test_transactional_mail_workflows_20261217.py`. CI pending.

Caller owns commit and rollback. Queued acceptance is not delivery; retries require provider-specific deduplication. Do not log payloads.
