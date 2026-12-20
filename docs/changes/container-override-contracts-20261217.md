# Add scoped dependency overrides and container testing assertions

Ten operations:
- `override_binding`
- `override_existing`
- `override_new`
- `override_factory`
- `assert_resolves`
- `assert_same_instance`
- `assert_distinct_instances`
- `assert_missing_binding`
- `assert_lifetime`
- `assert_scope_isolated`

Run `python -m pytest -q tests/test_container_override_contracts_20261217.py`. CI pending.
Synchronous test contexts only; do not mutate unrelated container bindings within an override scope.
