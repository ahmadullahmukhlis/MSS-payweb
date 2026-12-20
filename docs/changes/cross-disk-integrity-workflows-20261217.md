# Add checked cross-disk transfer planning and verification

Ten operations:
- `validate_transfer`
- `read_chunks`
- `object_manifest`
- `verify_source`
- `transfer_checked`
- `transfer_buffered`
- `transfer_report`
- `verify_destination`
- `transfer_verified`
- `compare_disks`

Run `python -m pytest -q tests/test_cross_disk_integrity_workflows_20261217.py`. CI pending.

The storage backend must consume streams fully and discard partial writes on failure. Post-write verification does not undo a failed write.
