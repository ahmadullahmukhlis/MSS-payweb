# SQLite database integrity diagnostics

Run a read-only SQLite quick_check during controlled maintenance. It may scan substantial data and does not check foreign key constraints or all index consistency.

Run `pytest tests/test_database_sqlite_integrity_check.py`.
