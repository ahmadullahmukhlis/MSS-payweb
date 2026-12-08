# Verified cross-disk streaming transfer

Transfer between local Storage adapters with a trusted expected checksum and byte budget. Destination atomicity depends on its put_stream implementation. Source data remains intact. Authorize both disk paths before transfer.

Run `pytest tests/test_storage_verified_cross_disk_transfer.py`.
