# orm-query-savepoint

Provide explicit nested transaction boundaries and isolated callback execution. SQLAlchemy flushes pending state when starting a savepoint; the caller owns the outer transaction and must account for database-specific savepoint behavior.

Import from `pyweb.orm_query_savepoint`. Run `python -m pytest tests/test_orm_query_savepoint_1558.py`.
