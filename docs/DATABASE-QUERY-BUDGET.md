# Database query count budget

Use on a dedicated SQLAlchemy connection to detect excess SQL statements in tests. The listener is removed on exit. Do not use on a globally shared connection or treat as a database resource quota.

Run `pytest tests/test_database_query_budget.py`.
