# Bounded read-only reporting transactions

Run server-owned SQLAlchemy SELECT reports with a bounded returned row count. PostgreSQL uses read-only transaction mode; SQLite and other engines only receive the statement-type guard, not database-enforced read-only mode. Never accept arbitrary SQL or expressions from untrusted clients.

Run `pytest tests/test_database_readonly_query_service.py`.
