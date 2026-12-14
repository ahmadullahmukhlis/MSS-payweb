# Explicit rollback-only transaction callbacks

Register bounded cleanup callbacks during a transaction. They run in reverse order after an ordinary transaction exception propagates from the database context. They are not durable compensation and must be idempotent; commit failures can have ambiguous outcomes, so never use these callbacks to infer that a remote transaction definitely did not commit.

Run `pytest tests/test_database_transaction_rollback_hooks.py`.
