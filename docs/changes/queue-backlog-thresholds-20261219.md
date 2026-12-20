# Add queue backlog threshold evaluation and fleet snapshots

- `validate_snapshot`
- `pending_count`
- `total_jobs`
- `validate_thresholds`
- `backlog_violations`
- `backlog_report`
- `require_healthy_backlog`
- `backlog_changes`
- `queue_report`
- `fleet_report`

Test: `python -m pytest -q tests/test_queue_backlog_thresholds_20261219.py`. CI pending.

Thresholds are snapshot-based, not worker liveness proof. Queues sharing a database may report the same jobs.
