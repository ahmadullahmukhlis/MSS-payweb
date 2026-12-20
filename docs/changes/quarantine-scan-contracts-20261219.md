# Add bounded staged upload scanning and verified promotion

- `validate_ingest_limits`
- `stage_upload`
- `scan_staged`
- `read_staged`
- `staged_upload`
- `scan_snapshot`
- `ingest_checked`
- `ingest_authorized`
- `scan_report`
- `ingest_expected`

Test: `python -m pytest -q tests/test_quarantine_scan_contracts_20261219.py`. CI pending.

Scanner must be trusted, synchronous, and enforce its own timeout. The staged file is private; the verified snapshot is buffered. Backend put must supply its own atomicity.
