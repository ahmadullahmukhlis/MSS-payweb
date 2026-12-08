# Named database connection registry

Register named Database instances in the application container and select a trusted connection name in service code. Transactions are independent; no cross-database atomicity is promised. Dispose engines at application shutdown.

Run `pytest tests/test_database_multi_connection_registry.py`.
