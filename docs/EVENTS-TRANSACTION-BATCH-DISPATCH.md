# Validated transactional event-to-job mapping

Map trusted domain event names to registered queue handlers and persist the batch in the caller's transaction. Roll back on persistence failure. Consumers must be idempotent.

Run `pytest tests/test_events_transaction_batch_dispatch.py`.
