# Add transactional migration row count snapshots and reconciliation gates

Ten implementation operations:
- `validate_bounds`
- `row_count`
- `count_within_bounds`
- `count_report`
- `require_filtered_count`
- `snapshot_counts`
- `count_deltas`
- `reconciliation_report`
- `require_reconciled`
- `verify_after_operation`

Run `python -m pytest -q tests/test_migration_row_reconciliation_20261219.py`. CI pending.

Counts do not prove row identity or content integrity. Caller owns transaction and must roll back on mismatch; operation must not commit or roll back, and concurrent writes must be controlled.
