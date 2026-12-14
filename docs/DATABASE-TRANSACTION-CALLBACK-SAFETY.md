# Database transaction rollback integration contract

Run a non-mutating transaction lifecycle probe against a configured database. This checks transaction cleanup, not persistence or isolation guarantees.

Run `pytest tests/test_database_transaction_callback_safety.py`.
