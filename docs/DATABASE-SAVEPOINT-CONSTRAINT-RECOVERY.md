# Savepoint integrity failure recovery adapter

Isolate an expected integrity failure in a nested savepoint without discarding the outer transaction. Flush pending ORM changes first. Callers must distinguish expected uniqueness conflicts from other integrity failures before retrying; use a dialect with reliable savepoint support.

Run `pytest tests/test_database_savepoint_constraint_recovery.py`.
