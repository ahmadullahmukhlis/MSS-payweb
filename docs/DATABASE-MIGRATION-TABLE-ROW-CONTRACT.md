# Bounded migration row count verification

Use a trusted table object in migration validation. Counts may scan large tables and do not prove content preservation. Control concurrent writers when comparing pre- and post-migration counts.

Run `pytest tests/test_database_migration_table_row_contract.py`.
