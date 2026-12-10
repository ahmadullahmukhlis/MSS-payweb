# Migration table dependency ordering

Derive table creation order from SQLAlchemy metadata and reject unresolved cyclic dependencies. Explicit use_alter constraints require separate migration handling.

Run `pytest tests/test_database_schema_table_dependency_order.py`.
