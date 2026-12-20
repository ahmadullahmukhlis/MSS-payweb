# event-idempotency-store

Bounded thread-safe process-local history of processed events, partitioned by consumer. Record only after successful processing. Eviction and process restarts remove history. This is not an atomic claim or durable exactly-once delivery mechanism.

Import from `pyweb.event_idempotency_store`. Run `python -m pytest tests/test_event_idempotency_store_1498.py`.
