# Reflected database column type compatibility

Check reflected SQLAlchemy column type families after migrations. Dialect-specific aliases, length, precision, nullability and defaults require separate checks.

Run `pytest tests/test_database_schema_column_type_contract.py`.
