# Add scheduler callback latency aggregation and threshold reporting

Ten operations:
- `validate_observations`
- `duration_samples`
- `mean_duration`
- `max_duration`
- `percentile_duration`
- `slow_callbacks`
- `callback_status_counts`
- `callback_latency_report`
- `latency_by_name`
- `require_latency_budget`

Run `python -m pytest -q tests/test_scheduler_latency_statistics_20261217.py`. CI pending.
