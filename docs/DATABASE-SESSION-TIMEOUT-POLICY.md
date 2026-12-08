# PostgreSQL transaction-local statement timeout

Apply within an existing PostgreSQL transaction. The timeout is transaction-local and resets at transaction end. A timed-out statement can require transaction rollback. Live PostgreSQL verification remains necessary.

Run `pytest tests/test_database_session_timeout_policy.py`.
