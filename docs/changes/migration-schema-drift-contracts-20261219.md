# Add table declaration drift inventory and migration readiness checks

Ten implementation operations:
- `declared_tables`
- `existing_tables`
- `missing_tables`
- `extra_tables`
- `missing_columns`
- `extra_columns`
- `drift_summary`
- `schema_report`
- `require_declared_columns`
- `require_schema_match`

Run `python -m pytest -q tests/test_migration_schema_drift_contracts_20261219.py`. CI pending.

Only table and column names are compared, not constraints or data types. Use a stable schema during inspection.
