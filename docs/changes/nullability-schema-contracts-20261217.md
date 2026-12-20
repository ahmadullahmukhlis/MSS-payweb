# Add schema nullability inventories and migration diagnostics

Ten operations:
- `column_nullability`
- `nullable_names`
- `nonnull_names`
- `unknown_nullability`
- `missing_columns`
- `nullability_changes`
- `nullability_summary`
- `require_nullability`
- `nullability_report`
- `tightened_columns`

Run `python -m pytest -q tests/test_nullability_schema_contracts_20261217.py`. CI pending.
