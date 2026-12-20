# Add bounded storage round-trip probes and readiness reporting

Ten operations:
- `probe_name`
- `validate_probe_payload`
- `random_probe_payload`
- `roundtrip_probe`
- `required_operations`
- `probe_status`
- `probe_disks_sampled`
- `unready_disks`
- `require_ready_disks`
- `probe_report`

Run `python -m pytest -q tests/test_storage_probe_contracts_20261217.py`. CI pending.

Use a dedicated probe namespace or disk; probes are real writes and deletes, and cleanup can fail. Readiness is a point-in-time check.
