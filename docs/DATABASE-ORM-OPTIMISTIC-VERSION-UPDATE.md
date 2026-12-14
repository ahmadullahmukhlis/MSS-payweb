# ORM version-checked record updates

Use with an explicitly authorized single-primary-key record and a nonnullable integer version column. This direct update bypasses framework global predicates; callers must enforce tenant and soft-delete conditions separately. Treat a false result as a conflict or missing record.

Run `pytest tests/test_database_orm_optimistic_version_update.py`.
