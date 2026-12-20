# Add immutable disk inventories and scoped registry selection

Subsets share the underlying disk objects, not copies of stored data. Registry mutation through disks is now disallowed.

Ten regression cases.

Run `pytest tests/test_storage_disk_registry_provider.py tests/test_storage_disk_registry_provider_b64.py`.
