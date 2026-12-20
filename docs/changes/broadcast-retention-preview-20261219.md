# Add authorized broadcast retention selection and exact deletion

- `validate_retention`
- `retention_cutoff`
- `validate_selection`
- `retention_preview`
- `validate_preview`
- `preview_report`
- `execute_retention`
- `retention_result`
- `require_complete`
- `execute_report`

Test: `python -m pytest -q tests/test_broadcast_retention_preview_20261219.py`. CI pending.

Trusted operator-generated previews only; deletion rechecks channel and timestamp, not snapshot identity.
