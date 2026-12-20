# Verify scanned uploads in bounded reads and reject scanner modifications before publication

Scanner must be trusted and synchronous. Final reading is bounded by the original size, but the accepted upload is still held in memory; this is not a sandbox against malicious scanner code.

Ten regression cases.

Run `pytest tests/test_storage_quarantine_ingest.py tests/test_storage_quarantine_ingest_b64.py`.
