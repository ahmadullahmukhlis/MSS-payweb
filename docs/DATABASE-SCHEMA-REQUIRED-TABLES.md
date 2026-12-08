# Database schema readiness contract

Use at startup or in migration CI to detect missing tables and columns. This is a minimum schema contract, not a replacement for Alembic revision verification or constraint and type validation.

Run `pytest tests/test_database_schema_required_tables.py`.
