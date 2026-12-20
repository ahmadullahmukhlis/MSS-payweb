# Add scheduled execution history summaries and stale-run inspection

Ten operations:
- `recent_by_state`
- `latest`
- `state_counts`
- `durations`
- `success_ratio`
- `stale_running`
- `recent_failures`
- `history_report`
- `last_completed`
- `history_names`

Run `python -m pytest -q tests/test_scheduler_history_diagnostics_20261217.py`. CI pending.
Reports cover bounded recent samples, not full history.
