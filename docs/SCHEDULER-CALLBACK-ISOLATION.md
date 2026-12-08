# Independent scheduler callback failure handling

Use as a composite synchronous scheduled callback to execute independent tasks and report failures. An exception from the optional reporting callback propagates. This is not a replacement for durable queues or per-task retry policies.

Run `pytest tests/test_scheduler_callback_isolation.py`.
