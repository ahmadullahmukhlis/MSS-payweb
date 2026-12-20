# Add timezone window diagnostics and schedule filtering

Ten operations:
- `local_instant`
- `crosses_midnight`
- `active_weekdays`
- `nominal_duration_seconds`
- `opening_weekday`
- `filter_instants`
- `first_allowed`
- `window_report`
- `with_weekdays`
- `with_hours`

Run `python -m pytest -q tests/test_execution_window_inspection_20261217.py`. CI pending.
Nominal duration is wall-clock duration, not actual elapsed time across DST.
