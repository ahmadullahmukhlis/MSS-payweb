# Add bounded queue drain controls and deterministic execution reports

Ten operations:
- `validate_drain_bounds`
- `drain_until`
- `drain_observed`
- `drain_with_elapsed`
- `is_idle`
- `budget_exhausted`
- `require_idle`
- `drain_summary`
- `drain_queue_set`
- `drain_rate`

Run `python -m pytest -q tests/test_queue_drain_control_20261217.py`. CI pending.
Deadlines are cooperative; they cannot interrupt an already running job. Queue-set budgets are shared and sequential.
