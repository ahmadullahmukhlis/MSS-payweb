# Validate bounded schema contracts and distinguish tables from views

Existing API enhancement. Views require explicit allow_views=True; table-only checks are the default.

## Regression contracts
1. present
2. missing table
3. missing columns
4. view denied
5. view allowed
6. require
7. snapshot
8. scalar
9. infinite
10. invalid flag

Run `pytest tests/test_database_schema_required_tables.py tests/test_database_schema_required_tables_b54.py`.
