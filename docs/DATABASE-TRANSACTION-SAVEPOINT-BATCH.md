# Independent savepoint batch processing

Process independent database records inside savepoints in a caller-owned transaction. Integrity failures are isolated; other errors propagate. External side effects are not rolled back. Verify behavior with each production database.

Run `pytest tests/test_database_transaction_savepoint_batch.py`.
