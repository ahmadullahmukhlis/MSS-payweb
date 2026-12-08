# Database column nullability contract

Compare reflected column nullability with an explicit application contract. Reflection semantics vary by dialect, especially for primary keys. Use alongside migration verification.

Run `pytest tests/test_database_schema_nullability_audit.py`.
