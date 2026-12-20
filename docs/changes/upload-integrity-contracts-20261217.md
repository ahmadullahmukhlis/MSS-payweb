# Add bounded verified upload manifests and checked storage ingestion

Ten operations:
- `validate_sha256`
- `validate_limits`
- `bounded_upload`
- `upload_manifest`
- `verify_manifest`
- `verified_upload_chunks`
- `put_checked`
- `buffer_verified_upload`
- `put_buffered`
- `put_with_report`

Run `python -m pytest -q tests/test_upload_integrity_contracts_20261217.py`. CI pending.

Streaming storage backends must exhaust the iterator and discard partial writes on failure. Use the buffered option when pre-write verification is required.
