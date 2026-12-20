# Add bounded transactional job batch serialization and dispatch contracts

- `validate_limits`
- `encode_payload`
- `prepare_job`
- `prepare_batch`
- `batch_summary`
- `dispatch_checked`
- `dispatch_authorized`
- `dispatch_report`
- `delayed_jobs`
- `require_registered_handlers`

Test: `python -m pytest -q tests/test_transactional_queue_admission_20261219.py`. CI pending.

Caller owns transaction and rollback; authorization callbacks must be trusted and side-effect free. JSON serialization and backend limits may differ.
