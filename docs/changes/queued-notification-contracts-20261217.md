# Add validated notification job preparation and bounded dispatch

Ten operations:
- `channel_names`
- `has_channel`
- `prepare`
- `payload_size`
- `dispatch_checked`
- `prepare_batch`
- `dispatch_batch`
- `batch_report`
- `deliver_checked`
- `require_channels`

Run `python -m pytest -q tests/test_queued_notification_contracts_20261217.py`. CI pending.

Batch writes may partially succeed without caller-owned transactions; delivery IDs do not enforce provider idempotency.
