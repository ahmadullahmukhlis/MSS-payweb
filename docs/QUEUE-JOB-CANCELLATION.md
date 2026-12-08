# Standalone queued job cancellation

Cancel only standalone pending jobs through a trusted operator authorization callback. Does not interrupt running jobs or alter batch/chain callback state. Use existing group cancellation for grouped jobs.

Run `pytest tests/test_queue_job_cancellation.py`.
