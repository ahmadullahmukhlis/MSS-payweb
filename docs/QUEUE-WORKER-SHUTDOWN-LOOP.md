# Cooperative queue worker shutdown

Run the existing Queue.once loop with a trusted shutdown flag. The current handler is allowed to finish; this does not interrupt jobs or replace supervised worker heartbeats.

Run `pytest tests/test_queue_worker_shutdown_loop.py`.
