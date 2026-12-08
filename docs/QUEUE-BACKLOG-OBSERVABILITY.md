# Queue backlog age and state monitoring

Call snapshot from an authorized operational dashboard or metrics exporter. It reports job states, age of the oldest ready job and expired leases without exposing payloads. Queries are observational and may reflect concurrent state changes. Consider indexes and query cost for large queues.

Run `pytest tests/test_queue_backlog_observability.py`.
