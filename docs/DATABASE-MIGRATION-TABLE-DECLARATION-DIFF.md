# Migration table column declaration difference report

Compare deployed column names with explicitly provided SQLAlchemy metadata. This read-only audit does not inspect all type, constraint or default semantics, nor does it generate or execute migrations. Use a stable schema during the check.

Run `pytest tests/test_database_migration_table_declaration_diff.py`.
