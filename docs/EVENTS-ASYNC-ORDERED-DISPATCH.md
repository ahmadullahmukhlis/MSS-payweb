# Ordered asynchronous event dispatch

Use an application-scoped bus for ordered async callbacks. Register listeners at startup. Sync callbacks must be nonblocking. Exceptions stop dispatch; this is not durable delivery or concurrent fanout.

Run `pytest tests/test_events_async_ordered_dispatch.py`.
