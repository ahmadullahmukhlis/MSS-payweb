# Add worker-scoped queue telemetry retention and non-destructive preview

Preview reports the eligible count within the selected batch, not the entire expired inventory. Worker filtering is repeated at deletion; concurrent changes may affect results.

Ten regression cases.

Run `pytest tests/test_queue_history.py tests/test_queue_history_b65.py`.
