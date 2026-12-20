# Add deterministic scheduler clock scenario operations

Ten operations:
- `from_datetime`
- `as_datetime`
- `advance_to`
- `advance_minutes`
- `advance_hours`
- `fork`
- `elapsed_since`
- `advance_and_tick`
- `tick_sequence`
- `tick_until`

Run `python -m pytest -q tests/test_scheduler_clock_scenarios_20261217.py`. CI pending.
