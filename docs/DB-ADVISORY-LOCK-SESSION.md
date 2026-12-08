# PostgreSQL transaction advisory locks

Use try_transaction_lock inside Database.transaction on PostgreSQL to coordinate cooperative operations. Locks release at transaction end. Hash collisions are possible; all participants must use the same namespace. Not tested against a live PostgreSQL instance.

Run `pytest tests/test_db_advisory_lock_session.py`.
