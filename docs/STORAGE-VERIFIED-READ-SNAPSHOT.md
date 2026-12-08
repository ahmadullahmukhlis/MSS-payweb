# Checksum-validated bounded storage read

Verify a bounded snapshot before parsing or serving storage objects. Expected digests must come from trusted metadata, not an untrusted object alongside the content. This is integrity verification, not authorization.

Run `pytest tests/test_storage_verified_read_snapshot.py`.
