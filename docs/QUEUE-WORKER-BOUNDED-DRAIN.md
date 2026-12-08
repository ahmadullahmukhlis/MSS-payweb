# Bounded queue worker drain operation

Drain a bounded number of existing Queue worker iterations, stopping on idle or elapsed budget. The deadline is cooperative between iterations and cannot interrupt an active handler. An iteration may reconcile a group instead of executing a job.

Run `pytest tests/test_queue_worker_bounded_drain.py`.
