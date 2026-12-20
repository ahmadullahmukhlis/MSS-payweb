# Add bounded NDJSON encoding and export manifests

Ten operations:
- `encode_record`
- `bounded_records`
- `encode_records`
- `record_size`
- `export_manifest`
- `export_checked`
- `project_records`
- `export_projection`
- `verify_manifest`
- `export_with_manifest`

Run `python -m pytest -q tests/test_ndjson_export_contracts_20261217.py`. CI pending.

Export atomicity depends on the storage backend; a digest verifies content, not authenticity.
