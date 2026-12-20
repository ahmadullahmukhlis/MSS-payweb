# Add container scope, nested lifetime and asynchronous isolation checks

- `validate_scoped_keys`
- `resolve_stable`
- `assert_distinct_scopes`
- `assert_nested_scope`
- `assert_scope_restored`
- `assert_requires_scope`
- `assert_singleton_shared`
- `assert_eviction`
- `assert_async_isolation`
- `scoped_isolation_report`

Test: `python -m pytest -q tests/test_container_scope_regression_workflows_20261219.py`. CI pending.

Use isolated test containers and factories that create distinct objects. Async workers enter separate scopes rather than inheriting one mutable scope.
