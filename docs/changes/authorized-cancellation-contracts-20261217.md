# Add authorized queue cancellation previews and batch result contracts

Ten operations:
- `validate_job_ids`
- `cancellation_preview`
- `preview_cancellations`
- `eligible_ids`
- `cancel_confirmed`
- `cancel_many`
- `cancelled_ids`
- `uncancelled_ids`
- `cancellation_report`
- `cancel_many_report`

Run `python -m pytest -q tests/test_authorized_cancellation_contracts_20261217.py`. CI pending.
All cancellation operations retain the authorization callback; previews can become stale and batch operations are not atomic.
