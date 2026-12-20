# Add database pool utilization and saturation diagnostics

Ten operations:
- `pool_capacity`
- `checked_out`
- `pool_utilization`
- `overflow_connections`
- `pool_saturated`
- `pool_changes`
- `pool_report`
- `database_pool_report`
- `require_pool_budget`
- `pool_summary`

Run `python -m pytest -q tests/test_pool_observability_contracts_20261217.py`. CI pending.
Utilization is relative to configured base pool size, not maximum overflow capacity. Unsupported metrics remain unknown.
