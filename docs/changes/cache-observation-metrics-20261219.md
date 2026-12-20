# Add bounded thread-safe cache operation metrics and latency budgets

- `validate_sample`
- `CacheMetrics`
- `observed_metrics`
- `operation_samples`
- `failure_ratio`
- `latency_percentile`
- `operation_report`
- `metrics_report`
- `budget_violations`
- `require_metrics_budget`

Test: `python -m pytest -q tests/test_cache_observation_metrics_20261219.py`. CI pending.

Reports describe the retained observation window, not historical service health. Empty samples are not proof of readiness.
