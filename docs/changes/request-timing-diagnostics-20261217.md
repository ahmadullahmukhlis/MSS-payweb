# Add validated request timing aggregation and bounded observation

Ten operations:
- `validate_observation`
- `validate_observations`
- `mean_latency`
- `percentile_latency`
- `status_counts`
- `incomplete_count`
- `slow_requests`
- `timing_report`
- `route_reports`
- `TimingRecorder`

Run `python -m pytest -q tests/test_request_timing_diagnostics_20261217.py`. CI pending.

Reports describe bounded observations, not complete traffic. Recorder is intended for a single event loop or external synchronization.
