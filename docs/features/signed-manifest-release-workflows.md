# Add signed manifest release workflows

Module: `pyweb.storage_authenticated_manifest`.

- `signed_manifest(signer,rows)`
- `open_signed_manifest(signer,document)`
- `encode_signed_manifest(signer,rows)`
- `decode_signed_manifest(signer,data,*,maximum=2097152)`
- `rotate_manifest_signer(previous,current,document)`
- `signed_manifest_subset(signer,document,names)`
- `merge_signed_manifests(signer,*documents)`
- `signed_manifest_delta(signer,before,after)`
- `verify_manifest_storage(signer,storage,document,*,max_bytes=104857600)`
- `signed_manifest_report(signer,document)`

Regression tests provide usage examples. CI execution pending.
