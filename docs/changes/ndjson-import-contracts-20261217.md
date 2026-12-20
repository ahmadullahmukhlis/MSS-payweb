# Add strict NDJSON record import validation and bounded inspection

Ten operations:
- `validate_limits`
- `decode_record`
- `strict_records`
- `collect_records`
- `require_fields`
- `allow_fields`
- `contract_records`
- `record_field_counts`
- `unique_records`
- `import_report`

Run `python -m pytest -q tests/test_ndjson_import_contracts_20261217.py`. CI pending.

Streaming validation may yield earlier rows before a later failure; wrap persistence in a transaction.
