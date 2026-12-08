# Database primary key structure contract

Verify ordered primary key definitions, including composite keys, on named tables during deployment checks. This does not prove foreign key integrity, sequence behavior or uniqueness of legacy data.

Run `pytest tests/test_database_schema_primary_key_contract.py`.
