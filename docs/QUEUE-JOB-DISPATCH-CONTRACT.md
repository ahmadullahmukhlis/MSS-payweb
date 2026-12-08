# Queue dispatch payload size contract

Validate JSON serialization and payload byte size before using the existing Queue dispatcher. This is an opt-in producer adapter, not a global queue limit.

Run `pytest tests/test_queue_job_dispatch_contract.py`.
