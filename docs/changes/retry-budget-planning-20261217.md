# Add bounded retry schedules and Retry-After handling

Runtime operations:
- `retry_after_delay`
- `bounded_retry_after`
- `retry_offsets`
- `fit_retry_budget`
- `attempts_within_budget`
- `retry_deadlines`
- `retry_schedule`
- `jittered_schedule`
- `next_retry_delay`
- `retry_plan_summary`

Run `python -m pytest -q tests/test_retry_budget_planning_20261217.py`. CI pending.
