# Retry transient database transactions

Use transact(db, callback) with the framework Database. Each retry opens a fresh transaction after known PostgreSQL serialization/deadlock or MySQL lock errors. Callbacks must be replay-safe and avoid external side effects; return detached values, not ORM entities.

Run `pytest tests/test_orm_transaction_retry.py`.
