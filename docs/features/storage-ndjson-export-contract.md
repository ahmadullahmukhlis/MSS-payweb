# Add storage ndjson export contract

Module: `pyweb.storage_atomic_ndjson_export`.

- `validate_export_record(record)`
- `export_record_checked(record,*,max_line=65536)`
- `export_unique_records(records,identity)`
- `export_transform_records(records,transform)`
- `export_record_batches(records,*,batch_size=100,max_rows=10000)`
- `export_snapshot(records,**limits)`
- `export_snapshot_checked(records,expected,**limits)`
- `export_snapshot_write(storage,name,records,*,overwrite=False,**limits)`
- `export_authorized_projection(storage,name,records,fields,*,actor,authorize,**limits)`
- `export_snapshot_response(records,**limits)`

Regression tests provide usage examples. Quota enforcement requires a lock shared by all writers. CI execution pending.
