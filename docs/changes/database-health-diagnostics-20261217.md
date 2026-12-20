# Add database readiness and transaction diagnostics

Ten operations:
- `connection_ready`
- `session_clean`
- `session_report`
- `require_clean_session`
- `pool_utilization`
- `supports_features`
- `missing_features`
- `required_tables_ready`
- `readiness_report`
- `database_identity`

Run `python -m pytest -q tests/test_database_health_diagnostics_20261217.py`. CI pending.
