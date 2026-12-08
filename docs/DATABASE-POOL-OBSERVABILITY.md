# Database connection pool diagnostics

Expose pool_snapshot to trusted operations tooling. Available metrics depend on the pool implementation. No connection credentials are returned; this is not a connectivity probe.

Run `pytest tests/test_database_pool_observability.py`.
