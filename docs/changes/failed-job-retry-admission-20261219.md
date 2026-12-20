# Add explicit failed-job retry admission and operator reports

- `validate_job_id`
- `validate_retry_ids`
- `retry_eligible`
- `retry_preview`
- `preview_retries`
- `eligible_retry_ids`
- `retry_confirmed`
- `retry_batch`
- `retry_report`
- `retry_batch_report`

Test: `python -m pytest -q tests/test_failed_job_retry_admission_20261219.py`. CI pending.

Authorization is rechecked by retry_failed; batch is not atomic, and external side effects must be idempotent.
