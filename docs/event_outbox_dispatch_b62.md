# Add scoped outbox backlog monitoring and confirmed delivered-event retention

Outbox delivery remains at-least-once and concurrent drains can duplicate events. Consumers must be idempotent; retention only deletes delivered rows within the explicit ID boundary.

Ten regression cases.

Run `pytest tests/test_event_outbox_dispatch.py tests/test_event_outbox_dispatch_b62.py`.
