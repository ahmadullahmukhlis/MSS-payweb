# Add transaction-bound database snapshot and rollback assertions

Ten operations:
- `validate_snapshot_limit`
- `row_snapshot`
- `snapshot_diff`
- `assert_snapshot_equal`
- `assert_unchanged_rows`
- `assert_active_transaction`
- `assert_no_transaction`
- `run_isolated`
- `assert_isolated_rollback`
- `transaction_detail_report`

Run `python -m pytest -q tests/test_transaction_test_assertions_20261217.py`. CI pending.

Use a dedicated test database; snapshots assume stable ordering and hashable row values for diffs. Existing savepoint isolation depends on backend support.
