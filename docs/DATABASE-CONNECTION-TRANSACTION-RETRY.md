# Fresh transaction retry for PostgreSQL serialization failures

Retries PostgreSQL serialization failures and deadlocks with a new transaction. Callback must be replay-safe and must not perform irreversible external side effects. Integration against a live database remains required.

Run `pytest tests/test_database_connection_transaction_retry.py`.
