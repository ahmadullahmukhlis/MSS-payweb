# Queue job deadline enforcement

Register DeadlineHandler with Queue and dispatch an envelope containing expires_at (Unix seconds) and data. Expired work is treated as successfully skipped, not failed. This does not interrupt an already-running handler; use application-level timeouts.

Run `pytest tests/test_queue_deadline_handlers.py`.
