# Support exact and minimum column length migration contracts

Existing API enhancement. Minimum checks require an explicit finite reflected length; unbounded text types do not satisfy this contract.

## Regression contracts
1. exact
2. mismatch
3. minimum
4. minimum failure
5. multiple
6. missing
7. unbounded type
8. invalid length
9. invalid mapping
10. invalid mode

Run `pytest tests/test_database_migration_column_length_audit.py tests/test_database_migration_column_length_audit_b54.py`.
