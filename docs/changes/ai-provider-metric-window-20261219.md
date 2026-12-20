# Add thread-safe AI provider observation windows and service budgets

- `validate_observation`
- `ProviderMetrics`
- `observe_provider`
- `select_operation`
- `failure_fraction`
- `latency_percentile`
- `operation_report`
- `provider_report`
- `budget_violations`
- `require_provider_budget`

Test: `python -m pytest -q tests/test_ai_provider_metric_window_20261219.py`. CI pending.

Metrics are a bounded in-process observation window, not provider availability guarantees.
