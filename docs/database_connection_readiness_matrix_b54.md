# Add optional connection readiness checks and bounded connection selection

Existing API enhancement. Optional connections do not affect readiness; the per-connection result still reports their failures.

## Regression contracts
1. ready
2. missing
3. optional
4. required
5. order
6. duplicate
7. unknown optional
8. scalar
9. empty
10. infinite

Run `pytest tests/test_database_connection_readiness_matrix.py tests/test_database_connection_readiness_matrix_b54.py`.
