# Add verified storage transfer plans

Module: `pyweb.storage_verified_cross_disk_transfer`.

- `transfer_manifest_row(name,target,expected_sha256,max_bytes,expected_size=None)`
- `prepare_transfer_plan(items,*,max_items=100,max_total_bytes=104857600)`
- `transfer_plan_summary(items,**limits)`
- `preflight_transfer(source,row)`
- `preflight_transfer_plan(source,items,**limits)`
- `transfer_new(source,destination,row)`
- `transfer_plan_authorized(source,destination,items,*,actor,authorize,**limits)`
- `verify_transfer_plan(destination,items,**limits)`
- `transfer_plan_targets(items,**limits)`
- `transfer_plan_bytes_remaining(items,*,max_total_bytes=104857600,**limits)`

Batch transfer is sequential, not an all-or-nothing transaction; requires atomic put_stream and overwrite enforcement from the destination.
Regression tests provide usage examples. CI execution pending.
