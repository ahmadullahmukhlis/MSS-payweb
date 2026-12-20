# Reject ambiguous NDJSON and support required fields and final newline policy

Records are streamed; callers needing all-or-nothing import must stage or transact downstream writes.

Ten regression cases.

Run `pytest tests/test_storage_ndjson_import_validation.py tests/test_storage_ndjson_import_validation_b64.py`.
