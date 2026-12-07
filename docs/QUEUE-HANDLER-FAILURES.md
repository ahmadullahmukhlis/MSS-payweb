# Queue handler failure classification

Register RetryableHandler with Queue.register(..., with_context=True). This provides opt-in bounded in-attempt retries with lease renewal and configurable exception types. Delays and handler durations must remain below the lease duration; handlers must be idempotent. Queue-level attempts still apply.

Run `pytest tests/test_queue_handler_failures.py`.
