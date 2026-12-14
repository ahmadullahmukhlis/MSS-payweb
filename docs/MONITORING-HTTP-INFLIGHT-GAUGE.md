# Concurrent HTTP request in-flight gauge

Install with a shared process-local gauge to measure concurrent HTTP executions, including exception paths. The peak is cumulative for the gauge lifetime, not a rolling window. Workers need external aggregation.

Run `pytest tests/test_monitoring_http_inflight_gauge.py`.
