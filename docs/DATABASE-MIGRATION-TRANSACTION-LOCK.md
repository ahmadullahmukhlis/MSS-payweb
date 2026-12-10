# PostgreSQL migration transaction lock guard

Use a common advisory lock key for cooperating PostgreSQL migration processes. Run migration operations on the yielded transaction. Real PostgreSQL concurrency verification is required.

Run `pytest tests/test_database_migration_transaction_lock.py`.
