# Add storage capacity and reserve planning diagnostics

Ten operations:
- `validate_capacity`
- `usage_ratio`
- `reserved_bytes`
- `usable_after_reserve`
- `can_store`
- `require_capacity`
- `capacity_changes`
- `capacity_report`
- `probe_disks`
- `insufficient_disks`

Run `python -m pytest -q tests/test_disk_capacity_planning_20261217.py`. CI pending.

Usage and capacity are advisory snapshots, not reservations or atomic quota enforcement.
