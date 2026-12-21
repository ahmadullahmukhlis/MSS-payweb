# Add storage manifest transfer planning

Module: `pyweb.storage_manifest_delta_report`.

- `manifest_inventory(rows,*,maximum=1000)`
- `manifest_bytes(rows,*,maximum=1000)`
- `manifest_digest(rows,*,maximum=1000)`
- `manifest_select(rows,names,*,maximum=1000)`
- `manifest_prefix(rows,prefix,*,maximum=1000)`
- `manifest_transfer_chunks(before,after,*,max_batch_bytes,maximum=1000)`
- `manifest_duplicate_content(rows,*,maximum=1000)`
- `manifest_require_unchanged(before,after,protected,*,maximum=1000)`
- `manifest_transfer_report(before,after,*,max_batch_bytes,maximum=1000)`
- `manifest_require_digest(rows,expected,*,maximum=1000)`

Conditional updates require a shared lock honored by all writers. Regression tests provide usage examples. CI execution pending.
