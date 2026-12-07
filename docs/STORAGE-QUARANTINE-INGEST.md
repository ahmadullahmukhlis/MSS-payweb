# Quarantined upload ingestion

Accept a binary stream and trusted scanner callback. The storage adapter must implement put(key, bytes); adapt the existing filesystem service if its API differs. Uploads are bounded, staged in a private temporary directory, scanned and checked for mutation before publication. This is not an antivirus engine; configure a real scanner and conservative memory limits.

Run `pytest tests/test_storage_quarantine_ingest.py`.
