# Add database registry inspection and readiness operations

Ten operations:
- `names`
- `has`
- `default_name`
- `require_connections`
- `missing_connections`
- `dialects`
- `by_dialect`
- `connection_report`
- `run_transaction`
- `probe_connections`

Run `python -m pytest -q tests/test_connection_registry_diagnostics_20261217.py`. CI pending.
