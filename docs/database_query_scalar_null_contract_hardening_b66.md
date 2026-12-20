# Preserve scoped scalar query limits and validate mapped fields

- Preserve limit zero
- Preserve limit one
- Reject multiple rows within limit two
- Preserve offset plus limit
- Report absent rows after offset
- Reject null selector
- Reject boolean selector
- Reject list selector
- Reject empty selector
- Reject unmapped selector

Run `python -m pytest tests/test_b66_database_query_scalar_null_contract.py -q`. Review stricter input contracts before deployment.
