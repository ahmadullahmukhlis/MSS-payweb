# Transactional event outbox dispatch

Use EventOutbox(db, events) with the existing Events service. Create its table via an application migration before use. Enqueue using the same SQLAlchemy session as the domain change. Run drain in a single worker; delivery is at least once, so handlers must be idempotent. Concurrent workers may duplicate delivery.

Run `pytest tests/test_event_outbox_dispatch.py`.
