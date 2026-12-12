# Numeric precision and scale migration contract

Verify reflected fixed-precision numeric declarations after migrations. This is especially useful for financial schemas; SQLite does not enforce precision and scale like PostgreSQL. Run against the actual production dialect before release.

Run `pytest tests/test_database_migration_numeric_precision_contract.py`.
