# Add strict nullability inventory validation and optional exact column coverage

Existing API enhancement. 

## Regression contracts
1. match
2. mismatch
3. missing
4. partial
5. exact
6. empty
7. unknown
8. invalid boolean
9. invalid name
10. invalid policy

Run `pytest tests/test_database_schema_nullability_audit.py tests/test_database_schema_nullability_audit_b54.py`.
