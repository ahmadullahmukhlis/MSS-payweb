# Preserve existing query limits in nullable scalar lookup

Existing API enhancement. Regression contracts:

1. null
2. value
3. missing
4. multiple
5. zero limit
6. one limit
7. descending
8. two limit
9. unknown
10. invalid column

Run `pytest tests/test_database_query_scalar_null_contract.py tests/test_database_query_scalar_null_contract_b54.py`.
