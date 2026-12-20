# Add handler-filtered backlog snapshots and ready versus delayed totals

Multi-query snapshots can reflect concurrent changes under read-committed isolation. Handler filtering includes unregistered jobs.

Ten regression cases cover normal, boundary and failure behavior.

Run `pytest tests/test_queue_backlog_observability.py tests/test_queue_backlog_observability_b62.py`.
