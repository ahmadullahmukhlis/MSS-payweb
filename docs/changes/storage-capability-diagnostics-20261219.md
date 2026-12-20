# Add storage round-trip capability checks and fleet diagnostics

- `missing_operations`
- `validate_probe_payload`
- `probe_payload`
- `binary_probe`
- `capability_report`
- `validate_disks`
- `probe_disks`
- `unready_disks`
- `require_ready_disks`
- `fleet_report`

Test: `python -m pytest -q tests/test_storage_capability_diagnostics_20261219.py`. CI pending.

Real writes/deletes on random reserved keys; use trusted operator-approved disks only.
