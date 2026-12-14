# Bounded metric label cardinality collector

Use a trusted static label allowlist to prevent unbounded process-local metric series. Unknown labels are aggregated without retention. Do not use customer IDs or other sensitive identifiers as labels.

Run `pytest tests/test_monitoring_bounded_metric_cardinality.py`.
