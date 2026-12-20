# Preflight bounded composite primary-key contracts

- Reject scalar keys
- Reject empty composite keys
- Reject duplicate columns
- Reject nonstring keys
- Validate table identifiers
- Cap key width
- Cap table count
- Validate schema
- Reject boolean limits
- Preserve composite-key order

Run `python -m pytest tests/test_b68_database_schema_primary_key_contract.py -q`. Acceptance tests added; execution pending CI. Stricter contracts reject malformed inputs.