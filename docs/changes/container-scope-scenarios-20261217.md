# Add container scope identity and lifecycle test contracts

Ten operations:
- `validate_keys`
- `scope_snapshot`
- `assert_scope_stability`
- `scope_samples`
- `leaked_keys`
- `assert_isolated_keys`
- `scope_report`
- `assert_same_across_scopes`
- `run_scoped`
- `run_scope_scenarios`

Run `python -m pytest -q tests/test_container_scope_scenarios_20261217.py`. CI pending.

Run in a single test context, not concurrently on a shared container. Identity checks assume object-valued bindings.
