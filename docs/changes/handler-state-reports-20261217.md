# Add queue handler state aggregation and backlog reporting

Ten operations:
- `validate_counts`
- `handler_totals`
- `state_totals`
- `state_by_handler`
- `idle_handlers`
- `handlers_over_threshold`
- `largest_backlogs`
- `count_changes`
- `handler_state_report`
- `require_backlog_limit`

Run `python -m pytest -q tests/test_handler_state_reports_20261217.py`. CI pending.
Counts cover the requested handlers only; limits are advisory snapshots.
