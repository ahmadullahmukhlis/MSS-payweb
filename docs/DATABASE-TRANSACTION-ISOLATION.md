# Explicit transaction isolation selection

Use for an independent unit of work with an explicit isolation level supported by the database driver. Does not join an existing transaction or automatically retry serialization failures. Test PostgreSQL and MySQL behavior before deployment.

Run `pytest tests/test_database_transaction_isolation.py`.
