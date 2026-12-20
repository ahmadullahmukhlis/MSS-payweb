# Add bounded streaming download integrity and staged verification

Ten operations:
- `validate_digest`
- `validate_budget`
- `bounded_download`
- `download_manifest`
- `require_manifest_digest`
- `verified_bytes`
- `verified_write`
- `verify_expected_size`
- `download_to_storage`
- `verify_download_report`

Run `python -m pytest -q tests/test_download_integrity_contracts_20261217.py`. CI pending.

Buffered writes verify before writing; the caller controls atomic persistence. Digests must be trusted.
