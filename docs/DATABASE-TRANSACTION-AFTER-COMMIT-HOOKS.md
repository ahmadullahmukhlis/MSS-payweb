# Explicit transaction after-commit callback execution

Register bounded in-process callbacks during a transaction and execute them only after successful commit. A callback failure does not undo committed data. This is not a durable outbox; critical delivery requires persistent event storage.

Run `pytest tests/test_database_transaction_after_commit_hooks.py`.
