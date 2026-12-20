# Ensure SQLite savepoints remain inside outer transactions and classify recoverable constraints

Recovery predicates are optional and run after the nested rollback. Callbacks must not commit or terminate the outer transaction.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_savepoint_constraint_recovery.py tests/test_database_savepoint_constraint_recovery_b56.py`.
