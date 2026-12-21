# Add ai embedding manifest workflows

Module: `pyweb.ai_embedding_inventory_digest`.

- `embedding_inventory(records,*,dimension,maximum=1000,max_bytes=1048576)`
- `embedding_record_digests(records,*,dimension,maximum=1000,max_bytes=1048576)`
- `embedding_inventory_delta(before,after,**limits)`
- `embedding_inventory_subset(records,identities,**limits)`
- `embedding_inventory_merge(left,right,**limits)`
- `embedding_inventory_manifest(records,**limits)`
- `embedding_verify_manifest(records,manifest,**limits)`
- `embedding_manifest_json(records,**limits)`
- `embedding_manifest_changes(before,after,**limits)`
- `embedding_manifest_require_no_removals(before,after,**limits)`

Regression tests provide usage examples. CI execution pending.
