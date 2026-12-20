# Add cache operation aggregation and bounded telemetry recording

Ten operations:
- `validate_record`
- `validate_records`
- `operation_counts`
- `failure_counts`
- `mean_latency`
- `percentile_latency`
- `slow_operations`
- `observation_report`
- `per_operation_reports`
- `CacheRecorder`

Run `python -m pytest -q tests/test_cache_observation_reports_20261217.py`. CI pending.

Reports cover bounded samples; use external synchronization for concurrent recorder access.
