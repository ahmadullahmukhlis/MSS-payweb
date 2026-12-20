# Add queue handler latency and outcome aggregation

Ten operations:
- `validate_samples`
- `handler_names`
- `handler_samples`
- `outcome_counts`
- `mean_latency`
- `percentile_latency`
- `failure_ratio`
- `slow_handlers`
- `latency_report`
- `per_handler_report`

Run `python -m pytest -q tests/test_queue_latency_reports_20261217.py`. CI pending.
