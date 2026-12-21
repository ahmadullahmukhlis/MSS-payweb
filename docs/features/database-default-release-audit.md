# Add database default release audit

Module: `pyweb.database_column_default_contract`.

- `default_inventory(db,table,*,schema=None)`
- `default_columns(inventory)`
- `defaultless_columns(inventory)`
- `default_changes(before,after)`
- `default_report(db,table,expected,*,schema=None,exact=False)`
- `default_batch_audit(db,requirements,*,schema=None)`
- `require_default_batch(db,requirements,*,schema=None)`
- `default_required_columns(db,table,names,*,schema=None)`
- `default_forbidden_columns(db,table,names,*,schema=None)`
- `default_release_gate(db,requirements,*,schema=None)`

Regression tests provide usage examples. CI execution pending.
