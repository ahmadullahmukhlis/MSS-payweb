# Storage checksum manifest verification

Generate a bounded streaming checksum manifest for selected storage objects and compare it with a trusted snapshot. Missing objects raise an error. The manifest is not a signature and does not prevent concurrent changes.

Run `pytest tests/test_storage_checksum_manifest.py`.
