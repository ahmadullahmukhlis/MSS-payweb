# Detect physical column names and optionally report undeclared tables

- Physical versus logical column names
- Missing column inventory
- Extra column inventory
- Extra table detection
- Backward-compatible default
- Missing table detection
- Declared column budget
- Actual column budget
- Table inventory budget
- Strict option validation

Run `python -m pytest tests/test_b69_database_migration_table_declaration_diff.py -q`. Tests added; execution pending CI.
