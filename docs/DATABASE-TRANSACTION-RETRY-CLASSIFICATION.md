# SQL transaction retry SQLSTATE classification

Classify PostgreSQL serialization failures and deadlocks for explicit full-transaction retry policies. Does not retry automatically; only repeat idempotent transaction bodies with bounded attempts.

Run `pytest tests/test_database_transaction_retry_classification.py`.
