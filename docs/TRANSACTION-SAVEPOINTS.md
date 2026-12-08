# Recoverable transaction savepoints

Use attempt(session, operation) inside Database.transaction() to isolate a recoverable integrity failure while preserving the outer unit of work. Unrelated pending writes are flushed before entering the savepoint. Unexpected exceptions propagate. Never treat external side effects as rollback-safe. Run pytest tests/test_transaction_savepoints.py. Validate behavior on the deployed database engine before production use.
