# Read-only transaction enforcement for PostgreSQL

Use for dedicated read-only PostgreSQL units of work. The database enforces read-only mode. This does not route traffic to replicas; live PostgreSQL verification is required.

Run `pytest tests/test_database_transaction_readonly.py`.
