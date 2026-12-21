# Add database foreign key inventory fix

Module: `pyweb.database_foreign_key_action_contract`.

- `foreign_key_action_inventory(db,table,*,schema=None)`
- `action_contract(inventory)`
- `action_inventory_document(inventory)`
- `action_inventory_from_document(document)`
- `action_policy_violations(inventory,*,allowed_delete,allowed_update)`
- `require_action_policy(inventory,**policy)`
- `foreign_key_action_batch(db,tables,*,schema=None)`
- `foreign_key_action_gate(db,requirements,*,schema=None)`
- `action_destructive_keys(inventory)`
- `action_inventory_equal(before,after)`

Regression tests provide usage examples. CI execution pending.
