# Add storage quarantine scan contract

Module: `pyweb.storage_quarantine_ingest`.

- `scan_manifest_validate(manifest)`
- `scan_bytes_manifest(data,*,max_bytes=1048576)`
- `scan_manifest_matches(data,manifest,*,max_bytes=1048576)`
- `scan_manifest_require(data,manifest,*,max_bytes=1048576)`
- `scan_all(*scanners)`
- `scan_with_manifest(stream,scan,expected,**limits)`
- `scan_ingest_new(stream,storage,key,scan,*,actor,authorize,**limits)`
- `scan_ingest_manifest(stream,storage,key,scan,expected,*,actor,authorize,**limits)`
- `scan_batch_prepare(entries,scan,*,max_total=1048576,max_bytes=1048576)`
- `scan_batch_report(entries,scan,**limits)`

Regression tests provide usage examples. Quota enforcement requires a lock shared by all writers. CI execution pending.
