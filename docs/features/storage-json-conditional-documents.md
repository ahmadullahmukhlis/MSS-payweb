# Add storage json conditional documents

Module: `pyweb.storage_atomic_json_document`.

- `document_bytes(value,*,maximum=1048576)`
- `document_decode(raw,*,maximum=1048576)`
- `document_canonical_digest(value,**limits)`
- `document_merge(value,patch,*,maximum=1048576)`
- `document_remove(value,fields,*,maximum=1048576)`
- `document_compare_swap(documents,name,expected,transform,*,lock)`
- `document_patch_if_current(documents,name,expected,patch,*,lock)`
- `document_snapshot(documents,name)`
- `document_versioned(value,version,*,maximum=1048576)`
- `document_upgrade(documents,name,expected,*,source,target,migrate,lock)`

Conditional updates require a shared lock honored by all writers. Regression tests provide usage examples. CI execution pending.
