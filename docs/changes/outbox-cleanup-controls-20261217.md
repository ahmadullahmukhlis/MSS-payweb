# Add explicit outbox cleanup planning and bounded execution reports

Ten operations:
- `validate_cleanup_limit`
- `preview_cleanup`
- `validate_cleanup_result`
- `remaining_selected`
- `cleanup_complete`
- `execute_cleanup`
- `cleanup_summary`
- `cleanup_batches`
- `cleanup_report`
- `require_cleanup_complete`

Run `python -m pytest -q tests/test_outbox_cleanup_controls_20261217.py`. CI pending.
Use a caller-approved terminal-state and retention predicate. The caller owns transaction commit/rollback. Completion concerns selected rows, not all matching rows.
