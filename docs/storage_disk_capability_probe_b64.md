# Add configurable create-only storage probes and verified cleanup

Requires a disk with atomic create-only put support. Cleanup only follows confirmed creation; use an application-controlled probe namespace.

Ten regression cases.

Run `pytest tests/test_storage_disk_capability_probe.py tests/test_storage_disk_capability_probe_b64.py`.
