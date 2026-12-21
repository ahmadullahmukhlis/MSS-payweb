# Add database transaction test contract

Module: `pyweb.testing_transaction_boundaries`.

- `session_pending_counts(session)`
- `assert_clean_session(session)`
- `assert_usable_session(session)`
- `assert_root_transaction(session)`
- `session_snapshot_pair(session,statement,operation,**limits)`
- `assert_session_snapshot_unchanged(session,statement,operation,**limits)`
- `assert_snapshot_delta(before,after,*,added=(),removed=())`
- `assert_query_row_count(session,statement,expected,**limits)`
- `assert_query_empty(session,statement,**limits)`
- `assert_query_single_row(session,statement,expected,**limits)`

Regression tests provide usage examples. CI execution pending.
