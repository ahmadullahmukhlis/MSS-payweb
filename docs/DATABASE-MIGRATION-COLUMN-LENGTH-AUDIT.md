# Migration column length compatibility audit

Check reflected length declarations after migrations. SQLite and other engines may not enforce declared string lengths identically.

Run `pytest tests/test_database_migration_column_length_audit.py`.
