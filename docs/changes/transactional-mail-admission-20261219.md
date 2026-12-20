# Add validated queued mail batch preparation and dispatch controls

- `validate_header`
- `validate_body`
- `prepare_message`
- `message_bytes`
- `prepare_batch`
- `batch_report`
- `send_checked`
- `send_authorized`
- `send_batch`
- `deliver_checked`

Test: `python -m pytest -q tests/test_transactional_mail_admission_20261219.py`. CI pending.

Caller owns transaction and rollback. Validation does not verify deliverability; sender and recipient authorization must reflect application policy. Worker delivery can be retried; provider deduplication is separate.
