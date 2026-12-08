# PostgreSQL blocked transaction diagnostics

Use with a restricted PostgreSQL monitoring account. Reports blocked backend identifiers and wait events, excluding SQL text and credentials. Does not terminate sessions or resolve deadlocks. PostgreSQL integration testing is required.

Run `pytest tests/test_database_postgres_lock_inspection.py`.
