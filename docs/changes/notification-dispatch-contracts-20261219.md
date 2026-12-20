# Add bounded notification job preparation and authorized batch delivery

- `validate_delivery`
- `validate_entry`
- `delivery_bytes`
- `prepare_deliveries`
- `delivery_summary`
- `dispatch_checked`
- `dispatch_authorized`
- `dispatch_batch`
- `deliver_checked`
- `channel_inventory`

Test: `python -m pytest -q tests/test_notification_dispatch_contracts_20261219.py`. CI pending.

Provider handlers must enforce their own delivery deduplication and privacy. Queued acceptance does not establish delivery. Caller owns transaction and rollback.
