# Queue worker lease health probe

Use as a diagnostic health check for existing SQL queues, including malformed running jobs without leases. Do not expose operational details publicly. This does not prove a worker is alive when no jobs are running.

Run `pytest tests/test_queue_worker_health_probe.py`.
