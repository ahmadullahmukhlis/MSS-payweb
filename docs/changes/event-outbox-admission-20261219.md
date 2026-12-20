# Add transactional outbox batch admission and metadata diagnostics

- `prepare_event`
- `prepare_batch`
- `require_transaction`
- `enqueue_checked`
- `enqueue_batch`
- `enqueue_authorized`
- `batch_report`
- `pending_page`
- `inventory_report`
- `drain_authorized`

Test: `python -m pytest -q tests/test_event_outbox_admission_20261219.py`. CI pending.

Caller owns transaction and rollback. Existing drain can duplicate delivery under concurrency or failure; use idempotent handlers and a single drain worker. Inventory is advisory and requires global operator access.
