# Add schema structural inspection and foreign key diagnostics

Ten implemented operations:
- `column_details`
- `nullable_columns`
- `required_columns`
- `column_defaults`
- `column_types`
- `indexed_columns`
- `unique_column_groups`
- `referenced_tables`
- `referencing_tables`
- `missing_columns`

Run `python -m pytest -q tests/test_schema_structural_inspection_20261217.py`. CI pending.
