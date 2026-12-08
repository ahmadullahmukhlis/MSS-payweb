# Transactional PostgreSQL notification adapter

Call in a PostgreSQL transaction to emit a commit-bound notification. NOTIFY is not durable message delivery and is visible to database listeners; send only non-sensitive wakeup identifiers. Live database tests remain necessary.

Run `pytest tests/test_database_postgres_notification.py`.
