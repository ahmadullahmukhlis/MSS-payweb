# Add transaction visibility and rollback verification utilities

- `require_transaction`
- `require_closed_transaction`
- `capture_rows`
- `snapshot_query`
- `assert_snapshot_unchanged`
- `run_isolated`
- `rollback_scope`
- `assert_savepoint_rollback`
- `snapshot_difference`
- `transaction_report`

Test: `python -m pytest -q tests/test_database_transaction_regression_workflows_20261219.py`. CI pending.

Use a dedicated test database and deterministic ordered SELECT statements. Savepoint tests must not commit the outer transaction; SQLite driver savepoint behavior differs from PostgreSQL. Row snapshots are not a full database audit.
