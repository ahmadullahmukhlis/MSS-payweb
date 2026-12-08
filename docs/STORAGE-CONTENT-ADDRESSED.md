# Content-addressed storage adapter

Supply trusted binary read/write adapters for local or object storage. SHA-256 determines stable paths and verifies retrieved bytes. Configure atomic writes, access control and size limits in the underlying storage. Content hashes are identifiers, not authorization tokens.

Run `pytest tests/test_storage_content_addressed.py`.
