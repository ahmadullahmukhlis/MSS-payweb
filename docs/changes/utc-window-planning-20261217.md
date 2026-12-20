# Add UTC scheduler window planning and transition inspection

Ten operations:
- `window_hours`
- `window_duration`
- `window_bounds`
- `next_opening`
- `seconds_until_open`
- `seconds_until_close`
- `filter_window_instants`
- `window_report`
- `require_window`
- `windowed_task_with_skip`

Run `python -m pytest -q tests/test_utc_window_planning_20261217.py`. CI pending.
