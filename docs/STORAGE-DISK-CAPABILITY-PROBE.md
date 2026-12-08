# Disposable storage compatibility probe

Use on a dedicated writable test disk to verify read, write and deletion operations with a random disposable object. It does not establish durability, distributed consistency or performance. Do not expose as an unauthenticated health endpoint.

Run `pytest tests/test_storage_disk_capability_probe.py`.
