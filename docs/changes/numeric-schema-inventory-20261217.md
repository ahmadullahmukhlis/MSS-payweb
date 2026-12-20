# Add numeric schema inventory and precision drift diagnostics

Ten operations:
- `numeric_inventory`
- `validate_precision`
- `integer_digits`
- `declared_numeric_columns`
- `unspecified_numeric_columns`
- `precision_mismatches`
- `precision_changes`
- `narrowed_capacity`
- `precision_report`
- `require_precision_report`

Run `python -m pytest -q tests/test_numeric_schema_inventory_20261217.py`. CI pending.
Declared precision does not prove existing rows fit a migration.
