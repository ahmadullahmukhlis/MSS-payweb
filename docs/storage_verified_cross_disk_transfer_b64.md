# Support exact-size verified transfers and create-only destination publication

The destination must consume the full iterator and publish atomically. The source is never deleted.

Ten regression cases.

Run `pytest tests/test_storage_verified_cross_disk_transfer.py tests/test_storage_verified_cross_disk_transfer_b64.py`.
