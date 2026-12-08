# Authorized pending job rescheduling

Reschedule authorized standalone pending jobs using an absolute Unix timestamp. The conditional update protects against concurrent claims and schedule changes. Running jobs and grouped jobs are intentionally excluded.

Run `pytest tests/test_queue_pending_reschedule.py`.
