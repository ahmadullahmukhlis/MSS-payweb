# Add storage verified upload admission

Module: `pyweb.storage_upload_digest_validation`.

- `upload_bytes_manifest(data,*,maximum=1048576)`
- `upload_expected_manifest(expected,size,*,maximum=1048576)`
- `upload_matches(data,expected,*,maximum=1048576)`
- `upload_require_bytes(data,expected,*,maximum=1048576)`
- `upload_stage(chunks,expected,*,maximum=1048576,max_chunks=10000)`
- `upload_authorized(storage,name,chunks,expected,*,actor,authorize,maximum=1048576)`
- `upload_batch_stage(entries,*,maximum=1048576,max_total=16777216)`
- `upload_batch_report(entries,**limits)`
- `upload_stream_chunks(stream,*,maximum=1048576,chunk_size=65536)`
- `upload_stream_verified(stream,expected,*,maximum=1048576)`

Regression tests provide usage examples. CI execution pending.
