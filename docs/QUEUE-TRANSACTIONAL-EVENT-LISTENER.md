# Transactional queued event listener

Register QueuedListener with the existing Events service for asynchronous handling. For transactional dispatch call dispatch with the domain session explicitly. Handlers must be idempotent. Existing Events.dispatch does not automatically propagate sessions.

Run `pytest tests/test_queue_transactional_event_listener.py`.
