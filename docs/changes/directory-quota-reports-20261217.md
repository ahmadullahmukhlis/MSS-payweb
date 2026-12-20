# Add directory usage quota validation and reporting

Ten operations:
- `validate_usage`
- `mean_file_size`
- `remaining_bytes`
- `remaining_files`
- `quota_status`
- `require_quota`
- `can_accept_file`
- `usage_changes`
- `quota_report`
- `require_directory_capacity`

Run `python -m pytest -q tests/test_directory_quota_reports_20261217.py`. CI pending.

Usage and capacity are advisory snapshots, not reservations or atomic quota enforcement.
