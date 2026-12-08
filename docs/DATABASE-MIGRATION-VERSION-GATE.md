# Alembic schema revision readiness gate

Use with deployments managed by Alembic and an explicit set of expected revision heads. This checks revision markers only; it neither runs migrations nor proves physical schema integrity. Projects using a different migration ledger must use their own readiness check.

Run `pytest tests/test_database_migration_version_gate.py`.
