# Add storage ndjson validated import

Module: `pyweb.storage_ndjson_import_validation`.

- `record_identity(record,key)`
- `record_schema(record,fields,*,required=())`
- `typed_records(storage,name,fields,*,required=(),**limits)`
- `project_records(storage,name,fields,**limits)`
- `record_batches(storage,name,*,batch_size=100,**limits)`
- `record_import_plan(storage,name,*,identity,**limits)`
- `record_import_checked(storage,name,consume,*,identity,**limits)`
- `record_import_transaction(db,storage,name,consume,*,identity,**limits)`
- `record_import_report(storage,name,*,identity,**limits)`
- `record_import_authorized(storage,name,consume,*,identity,actor,authorize,**limits)`

Conditional updates require a shared lock honored by all writers. Regression tests provide usage examples. CI execution pending.
