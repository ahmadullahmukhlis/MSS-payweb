# Atomic checksum-verified storage ingestion

Use the local Storage atomic stream writer to verify an authoritative SHA-256 digest before replacing a file. Authorize writes and independently validate content safety. A digest supplied by an untrusted uploader does not authenticate content.

Run `pytest tests/test_storage_upload_digest_validation.py`.
