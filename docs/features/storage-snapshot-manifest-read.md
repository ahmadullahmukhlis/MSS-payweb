# Add storage snapshot manifest read

Module: `pyweb.storage_verified_read_snapshot`.

- `snapshot_entry(storage,name,*,max_bytes=1048576)`
- `snapshot_expected(entry,*,max_bytes=1048576)`
- `read_manifest_entry(storage,name,entry,*,max_bytes=1048576)`
- `read_manifest_text(storage,name,entry,**limits)`
- `snapshot_manifest_budget(entries,*,maximum=100, max_total=16777216)`
- `read_manifest_batch(storage,entries,*,actor,authorize,max_total=16777216)`
- `snapshot_batch_metadata(storage,names,*,max_total=16777216)`
- `snapshot_verified_response(storage,name,entry,*,actor,authorize,media_type='application/octet-stream',max_bytes=1048576)`
- `snapshot_compare_entry(storage,name,entry,**limits)`
- `snapshot_manifest_digest(entries,**limits)`

Regression tests provide usage examples. CI execution pending.
