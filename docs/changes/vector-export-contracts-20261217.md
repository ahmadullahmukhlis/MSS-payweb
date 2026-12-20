# Add authorized vector export validation and bounded serialization

Ten operations:
- `validate_export`
- `export_ids`
- `dimension_counts`
- `require_dimensions`
- `export_json`
- `export_digest`
- `export_metadata`
- `export_report`
- `export_collection_json`
- `export_collection_report`

Run `python -m pytest -q tests/test_vector_export_contracts_20261217.py`. CI pending.
Export authorization remains mandatory; digests are content checks, not authentication. Do not log exported text or vectors.
