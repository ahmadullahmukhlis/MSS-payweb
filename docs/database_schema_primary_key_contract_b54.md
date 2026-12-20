# Add order-aware primary key contracts with bounded metadata validation

Existing API enhancement. The default preserves primary-key order; unordered comparison is an explicit opt-in and does not establish index equivalence.

## Regression contracts
1. ordered
2. reversed
3. unordered
4. wrong columns
5. single
6. missing
7. duplicate
8. scalar
9. infinite
10. invalid mode

Run `pytest tests/test_database_schema_primary_key_contract.py tests/test_database_schema_primary_key_contract_b54.py`.
