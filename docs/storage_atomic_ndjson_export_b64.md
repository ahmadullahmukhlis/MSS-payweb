# Add create-only NDJSON export and per-record byte budgets

Line budgets include the newline. Atomicity requires a disk implementing atomic put_stream.

Ten regression cases.

Run `pytest tests/test_storage_atomic_ndjson_export.py tests/test_storage_atomic_ndjson_export_b64.py`.
