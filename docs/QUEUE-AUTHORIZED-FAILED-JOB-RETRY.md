# Authorized standalone failed-job retry

Authorize retries of standalone failed jobs inside the same transaction as the state update. Grouped jobs must use the existing group-aware retry service. Job handlers must be replay-safe.

Run `pytest tests/test_queue_authorized_failed_job_retry.py`.
