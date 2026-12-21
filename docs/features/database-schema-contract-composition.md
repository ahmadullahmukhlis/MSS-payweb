# Add database schema contract composition

Module: `pyweb.database_schema_required_tables`.

- `schema_contract_from_metadata(metadata,*,schema=None)`
- `schema_contract_subset(contract,tables)`
- `schema_contract_changes(before,after)`
- `schema_contract_json(contract)`
- `schema_contract_from_json(raw)`
- `schema_contract_digest(contract)`
- `schema_contract_check_many(db,contracts)`
- `schema_contract_require_many(db,contracts)`
- `schema_contract_gate(db,contract)`
- `schema_contract_missing_tables(contract,db)`

Regression tests provide usage examples. CI execution pending.
