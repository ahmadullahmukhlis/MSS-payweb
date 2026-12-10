# Thread-safe bounded latency histogram

Collect process-local latency observations using fixed buckets and a thread-safe snapshot. The last cumulative count includes observations above the highest bound. This does not aggregate across processes or expose a Prometheus endpoint.

Run `pytest tests/test_monitoring_bounded_latency_histogram.py`.
