# Add delayed authorized retries and compare-and-swap job state checks

The authorization callback must be read-only. Compare-and-swap checks selected job state fields, not arbitrary policy dependencies.

Ten regression cases cover normal, boundary and failure behavior.

Run `pytest tests/test_queue_authorized_failed_job_retry.py tests/test_queue_authorized_failed_job_retry_b62.py`.
