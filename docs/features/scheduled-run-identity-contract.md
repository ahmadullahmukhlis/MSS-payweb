# Add scheduled run identity contract

Module: `pyweb.scheduler_run_key`.

- `run_identity(name,instant,*,namespace='default')`
- `parse_run_identity(document)`
- `run_identity_json(name,instant,**options)`
- `run_identity_from_json(raw)`
- `run_identity_batch(name,instants,*,namespace='default')`
- `run_identity_index(documents)`
- `run_identity_pending(documents,completed)`
- `run_identity_partition(documents)`
- `run_identity_changes(previous,current)`
- `run_identity_claim(document,claim,dispatch)`

Regression tests provide usage examples. CI execution pending.
